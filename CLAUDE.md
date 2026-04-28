# 视频审核系统 (Video Review System)

## 项目概述

基于 DeepSeek-OCR 的 Web 端视频审核系统。输入短视频（20-70s，后续支持批量），输出"通过审核"或"未通过审核"结果。未通过时附带具体原因。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | FastAPI（Python） |
| 前端 | HTML + HTMX + Tailwind CSS |
| OCR 引擎 | DeepSeek-OCR（本地 GPU 运行） |
| LLM 审核 | DeepSeek API |
| 知识库 | JSON 文件（手动维护） |

## 审核原因

1. **品牌名错误** — 品牌名/产品名写错（如"韦思卡尔"写成其他）
2. **常规错字** — 通用错别字、术语书写错误（如"活鳃叠片"写成"活塞碟片"）
3. **型号信息匹配错误** — A 产品的视频中错用了 B 产品的卖点信息

## 系统架构

```
┌─────────────┐    上传视频     ┌───────────────────────────────────┐
│  浏览器      │ ──────────→   │          FastAPI 后端              │
│  (HTMX页面)  │               │                                   │
│              │ ←────── 结果 ─│  ┌─────────┐  ┌─────────────────┐ │
└─────────────┘               │  │FFmpeg   │  │ 产品知识库       │ │
                              │  │抽帧     │  │ (JSON)          │ │
                              │  └────┬────┘  └─────────────────┘ │
                              │       ▼                            │
                              │  ┌─────────┐  ┌─────────────────┐ │
                              │  │DeepSeek │  │ 错误知识库       │ │
                              │  │-OCR     │  │ (JSON)          │ │
                              │  └────┬────┘  └─────────────────┘ │
                              │       ▼                            │
                              │  ┌────────────────────────────┐    │
                              │  │       审核管线              │    │
                              │  │  ┌───────────────────┐     │    │
                              │  │  │ 阶段1: 规则匹配    │     │    │
                              │  │  │ - 产品归属自动检测 │     │    │
                              │  │  │ - 错误知识库查品牌 │     │    │
                              │  │  │ - 关键词预检      │     │    │
                              │  │  └────────┬──────────┘     │    │
                              │  │           ▼                │    │
                              │  │  ┌───────────────────┐     │    │
                              │  │  │ 阶段2: DeepSeek   │     │    │
                              │  │  │ LLM 综合判断      │     │    │
                              │  │  └────────┬──────────┘     │    │
                              │  └───────────┼────────────────┘    │
                              │               ▼                    │
                              │        通过 / 未通过 + 原因         │
                              └───────────────────────────────────┘
```

## 核心流程

```
上传视频 → FFmpeg 抽帧（1fps 固定间隔）→ DeepSeek-OCR 逐帧识别
    → 文本汇总去重（合并相邻帧相同文本）
    → 规则预检（错误知识库匹配 + 产品归属检测）
    → DeepSeek LLM 终判
    → 返回结果
```

### FFmpeg 抽帧策略

- **方式**：固定间隔 1fps 均匀采样
- **原因**：scene 检测只能捕捉画面变化，无法可靠检测纯字幕滚动；1fps 对 20-70s 视频产生 20-70 帧，OCR 压力可控
- **后处理**：OCR 完成后做文本去重，合并相邻帧的重复内容
- **后续优化**：抽帧是独立模块，未来可替换为场景检测 + 字幕区域变化检测的混合策略

## 数据流

### 输入
- 视频文件（MP4 等常见格式）
- 时长范围：20-70 秒
- 后续：批量上传支持
- **测试视频路径**：`F:\Program Files\Video-fixer\test-videos\test.mp4`

### 输出
```json
{
  "status": "pass" | "fail",
  "product_id": "M5" | "85T" | "80T Pro",
  "reasons": [
    {
      "type": "brand_error" | "typo" | "model_mismatch",
      "detail": "具体描述",
      "matched_text": "OCR 提取的原文"
    }
  ]
}
```

## 知识库结构

### 产品知识库 (`knowledge/products.json`)

三级结构：产品 → 属性 → 规则

```json
{
  "products": [
    {
      "id": "M5",
      "full_name": "韦思卡尔黑积木3.0净水器",
      "aliases": ["黑积木3.0", "纯矿双饮净水器"],
      "key_selling_points": [...],
      "rules": {
        "naming": { "correct_name": "", "forbidden_terms": [], "preferred_terms": [] },
        "forbidden_claims": [],
        "must_mention": [],
        "common_errors": []
      }
    }
  ]
}
```

### 错误知识库 (`knowledge/errors.json`)

错误写法 → 正确写法映射

```json
{
  "brand_errors": {
    "韦思卡尔": ["威思卡尔", "维斯卡尔", "韦斯卡"],
    "杜邦陶氏": ["杜邦道氏", "杜邦涛氏"]
  },
  "term_errors": {
    "活鳃叠片滤芯": ["活塞碟片滤芯", "活腮叠片"],
    "净脏分离": ["净污分离"]
  }
}
```

## 产品对照表

| 产品 ID | 完整名称 | 关键区分词 |
|---------|----------|-----------|
| M5 | 韦思卡尔黑积木3.0净水器 | 黑积木、纯矿双饮、RO膜、母婴、弱碱 |
| 85T | 韦思卡尔反重力前置过滤器 | 反重力、15吨大流量、叠片滤芯、前置 |
| 80T Pro | 韦思卡尔全自动反重力前置过滤器 | 全自动、定时清洗、活鳃式、防水 |

## 命名规范要点

### M5
- 正确全称：韦思卡尔黑积木3.0净水器
- 可说"鲜矿水""矿物质水"，**不可说"矿泉水"**
- 只说"母婴认证"，不说"cclc"
- 滤芯名称统一：**杜邦陶氏RO膜**
- 有效过滤110种有害物质（不是110**多**种）
- 不能把产品和身体健康形成因果关系

### 85T
- 正确全称：韦思卡尔反重力前置过滤器
- 渗透滤芯说"活鳃叠片滤芯"（不是活塞碟片）
- 脏污说"净脏分离"（不是净污分离）
- 不说"包安装"（安装已收费）
- 三个必提卖点：15吨大通量 / 水驱滤盾实时刮洗+360°旋喷反冲洗 / 疏水性抗污抑菌叠片滤芯

### 80T Pro
- 正确全称：韦思卡尔全自动反重力前置过滤器
- 不体现杀菌率
- 前置过滤器只过滤不能饮用，不能有喝水的画面
- 说"IPX5防水效果"

## 提出的但未纳入 MVP 的功能

- 历史审核记录查询
- 云端部署方案
- 用户权限管理

## 架构演进规划

### V1 → V2 路线

```
V1: 视频 → 抽帧 → OCR → 审核画面文字
V2: 视频 → 抽帧 → OCR → 审核画面+字幕+口播一致性
                ↘ ASR ↗
```

### 核心抽象：TextExtractor 接口

V1 的 OCR 和 V2 的 ASR 共享同一抽象层，审核管线只依赖 `TextSegment`，不关心文字来源。

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

class TextSource(Enum):
    OCR = "ocr"
    ASR = "asr"

@dataclass
class TextSegment:
    source: TextSource        # 来源：ocr / asr
    text: str                 # 识别出的文字
    timestamp_sec: float      # 视频时间点（秒）
    confidence: float         # 识别置信度 0-1
    bbox: tuple | None = None     # OCR：文字在画面中的位置 (x1,y1,x2,y2)
    speaker: str | None = None    # ASR：说话人标识
    duration_sec: float | None = None  # ASR：语音持续时长

class TextExtractor(ABC):
    @abstractmethod
    async def extract(self, video_path: str) -> list[TextSegment]:
        ...
```

### V1 实现

注册 `OCRExtractor` 即可，输出 `List[TextSegment]`，`source` 始终为 `ocr`。

### V2 扩展

加一个 `ASRExtractor` 实现，在 extractor 列表中注册。审核管线逻辑零改动，输出模型新增 `source` 字段区分文字来源。

### 预留要点

| 组件 | 预留接口 | V1 做法 | V2 做法 |
|---|---|---|---|
| 文字提取 | `TextExtractor.extract()` → `List[TextSegment]` | 只注册 OCRExtractor | 加 ASRExtractor |
| 审核管线 | 入参 `List[TextSegment]`，不关心来源 | 直接使用 | 不变 |
| 输出模型 | `source` 字段标记文字来源 | 始终为 "ocr" | 自动区分 |
| 配置 | 可开关的 extractor 列表 | 只配 OCR | 加 ASR 配置项 |

### 不要过度设计

- 不做插件系统、动态加载、抽象工厂
- extractors 就是一个简单的 list
- 现阶段 `TextExtractor` 只有一个 `extract()` 方法即可

---

## V2 架构优化设计

### 设计原则

1. **不引入 RAG、embedding、向量数据库** — 系统不是开放式知识问答系统
2. **知识库分两层**：Wiki/Markdown 维护层（给人看）→ 可执行规则库（给程序读）
3. **审核管线三层判断**：确定性规则 → 产品归属与冲突 → LLM 复核
4. **LLM 只处理模糊、冲突、警告情况**，不做主判断
5. **每条规则可测试、可追踪、有唯一 rule_id**

### 知识库结构

```
knowledge/
├── wiki/                          # Markdown 维护层（给人维护，程序不读）
│   ├── products/
│   │   ├── M5.md
│   │   ├── 85T.md
│   │   └── 80T_Pro.md
│   ├── brand_rules.md
│   ├── term_rules.md
│   ├── compliance_rules.md
│   └── update_log.md
│
├── rules/                         # 可执行规则库（程序读取）
│   ├── products.json              # 产品定义与区分规则
│   ├── brand_errors.json          # 品牌名错误规则
│   ├── term_errors.json           # 术语错误规则
│   ├── forbidden_claims.json      # 禁用宣传语规则
│   ├── must_mentions.json         # 必提项规则
│   ├── model_conflicts.json       # 型号冲突规则
│   └── rule_index.json            # 规则索引
│
└── cases/
    ├── positive_cases.json        # 应通过案例
    ├── negative_cases.json        # 应拒绝案例
    └── regression_cases.json      # 回归测试案例
```

### 规则 Schema

每条规则的结构化 schema：

```json
{
  "rule_id": "85T_TERM_001",
  "product_id": "85T",
  "scope_product": null,
  "rule_type": "term_error",
  "correct_text": "活鳃叠片滤芯",
  "wrong_patterns": ["活塞碟片滤芯", "活塞碟片", "活腮叠片"],
  "forbidden_patterns": [],
  "required_patterns": [],
  "allowed_patterns": [],
  "match_mode": "exact | regex | fuzzy",
  "severity": "critical | high | medium | low | warning",
  "action": "fail | warn | info",
  "explanation": "术语错误：应为“活鳃叠片滤芯”，不应写作“活塞碟片滤芯”。",
  "enabled": true
}
```

#### 规则文件说明

**products.json** — 产品定义，包含 full_name、aliases、discriminators（区分词）、key_selling_points（独有卖点，用于冲突检测）：

```json
{
  "products": [
    {
      "id": "M5",
      "full_name": "韦思卡尔黑积木3.0净水器",
      "aliases": ["黑积木3.0", "纯矿双饮净水器"],
      "discriminators": {
        "include": ["黑积木", "纯矿双饮", "RO膜", "弱碱"],
        "exclude": ["反重力", "前置过滤器"]
      },
      "key_selling_points": [
        "杜邦陶氏RO膜，8年长效",
        "母婴认证",
        "弱碱水",
        "纯矿双轨"
      ],
      "exclusive_selling_points": ["RO膜", "母婴认证", "弱碱水", "纯矿双轨"]
    }
  ]
}
```

**brand_errors.json** — 品牌名错误规则：

```json
{
  "rules": [
    {
      "rule_id": "BRAND_001",
      "scope_product": null,
      "rule_type": "brand_error",
      "correct_text": "韦思卡尔",
      "wrong_patterns": ["威思卡尔", "维斯卡尔", "韦斯卡"],
      "match_mode": "exact",
      "severity": "critical",
      "action": "fail",
      "explanation": "品牌名错误：应为“韦思卡尔”",
      "enabled": true
    }
  ]
}
```

**term_errors.json** — 术语错误规则：

```json
{
  "rules": [
    {
      "rule_id": "85T_TERM_001",
      "product_id": "85T",
      "rule_type": "term_error",
      "correct_text": "活鳃叠片滤芯",
      "wrong_patterns": ["活塞碟片滤芯", "活腮叠片"],
      "match_mode": "exact",
      "severity": "high",
      "action": "fail",
      "explanation": "术语错误：应为“活鳃叠片滤芯”",
      "enabled": true
    }
  ]
}
```

**forbidden_claims.json** — 禁用宣传语规则：

```json
{
  "rules": [
    {
      "rule_id": "85T_CLAIM_001",
      "product_id": "85T",
      "rule_type": "forbidden_claim",
      "forbidden_patterns": ["包安装", "免费安装"],
      "match_mode": "exact",
      "severity": "high",
      "action": "fail",
      "explanation": "85T 不可宣传“包安装”（安装已收费）",
      "enabled": true
    },
    {
      "rule_id": "M5_CLAIM_001",
      "product_id": "M5",
      "rule_type": "forbidden_claim",
      "forbidden_patterns": ["矿泉水"],
      "allowed_patterns": ["鲜矿水", "矿物质水"],
      "match_mode": "exact",
      "severity": "high",
      "action": "fail",
      "explanation": "M5 不可说“矿泉水”，可以说“鲜矿水”或“矿物质水”",
      "enabled": true
    }
  ]
}
```

**model_conflicts.json** — 型号冲突规则（A 产品视频中出现 B 产品独有卖点）：

```json
{
  "conflicts": [
    {
      "rule_id": "CONFLICT_85T_TO_M5",
      "product_a": "85T",
      "product_b": "M5",
      "conflict_patterns": ["RO膜", "母婴认证", "弱碱水"],
      "severity": "high",
      "action": "fail",
      "explanation": "85T 视频中不应出现 M5 的净水器卖点",
      "enabled": true
    }
  ]
}
```

### 三层审核管线

```
OCR 文本 → TextNormalizer（清洗归一化）
                ↓
    ┌─────── 第一层：RuleEngine ────────┐
    │  - brand_errors 匹配              │
    │  - term_errors 匹配               │
    │  - forbidden_claims 匹配          │
    │  - must_mentions 检查             │
    │  - critical/high 命中 → 直接 fail │
    └──────────────┬───────────────────┘
                   ↓
    ┌────── 第二层：ProductRouter + ConflictChecker ──────┐
    │  - 基于 discriminators 做产品打分                   │
    │  - 输出 product_id + confidence                     │
    │  - 检查模型冲突（A 视频含 B 卖点）                  │
    │  - 产品不明确 → product_ambiguous                   │
    └──────────────┬─────────────────────────────────────┘
                   ↓
    ┌────────── 第三层：LLMVerifier ──────────┐
    │  - 只处理 ambiguous/warning/conflict     │
    │  - 结构化输入（OCR文本 + 候选产品 +     │
    │    命中规则 + 产品规则摘要）             │
    │  - 输出 pass/fail/warning/               │
    │    need_human_review                     │
    │  - 证据不足 → need_human_review          │
    └─────────────────────────────────────────┘
```

### 模块设计

#### 1. TextNormalizer

```
app/services/text_normalizer.py

class TextNormalizer:
    - normalize(text: str) → str
      功能：全角→半角、空格归一化、标点归一化、数字归一化

    - normalize_segments(segments: list[TextSegment]) → list[TextSegment]
      功能：对每个 segment 的 text 做 normalize
```

#### 2. RuleEngine

```
app/services/rule_engine.py

@dataclass
class RuleHit:
    rule_id: str
    rule_type: str
    severity: str
    action: str
    detail: str
    matched_text: str
    correct_text: str | None
    timestamp_sec: float | None
    source: str
    bbox: tuple | None

class RuleEngine:
    - load_rules() → None
      从 knowledge/rules/ 加载所有规则文件

    - evaluate(text: str, segments: list[TextSegment]) → list[RuleHit]
      执行 exact match / regex match / wrong_patterns match
      forbidden_patterns match / required_patterns check

    - has_critical_or_high(hits: list[RuleHit]) → bool
      检查是否有 critical/high 命中

    export function: run_rule_engine(segments) → (rule_hits, should_fail)
```

#### 3. ProductRouter

```
app/services/product_router.py

@dataclass
class ProductRouteResult:
    product_id: str | None
    confidence: float
    matched_signals: list[str]
    ambiguous_candidates: list[str]

class ProductRouter:
    - route(all_text: str) → ProductRouteResult
      基于 full_name → aliases → discriminators 依次匹配打分
      include 命中加分，exclude 命中减分
      最高分 > 阈值 → 确定归属
      多产品分接近 → ambiguous
      无匹配 → unknown
```

#### 4. ConflictChecker

```
app/services/conflict_checker.py

class ConflictChecker:
    - check(product_id: str, all_text: str) → list[RuleHit]
      加载 model_conflicts.json
      检查当前产品文本中是否出现其他产品的 exclusive_selling_points
      命中 → 生成 model_mismatch 类型的 RuleHit
```

#### 5. LLMVerifier

```
app/services/llm_verifier.py

@dataclass
class LLMResult:
    status: str  # pass / fail / warning / need_human_review
    reasons: list[RuleHit]
    llm_called: bool

class LLMVerifier:
    - verify(segments, product_route, rule_hits) → LLMResult
      只处理 ambiguous / warning / conflict 情况
      输入结构化数据，不传原始 products.json
      传规则摘要（与当前产品相关规则的 rule_id、pattern、action）
      LLM 输出必须是 JSON，不能引入额外审核标准
      证据不足 → need_human_review
```

#### 6. 新版 Review Pipeline

```
app/services/review.py → 重写 run_review()

async def run_review(video_path: str) -> dict:
    # Step 0: OCR 提取
    segments = await OCRExtractor().extract(video_path)

    # Step 0.5: 文本归一化
    normalizer = TextNormalizer()
    segments = normalizer.normalize_segments(segments)
    all_text = merge_segments(segments)

    # Step 1: 规则引擎
    rule_engine = RuleEngine()
    rule_hits = rule_engine.evaluate(all_text, segments)
    if rule_engine.has_critical_or_high(rule_hits):
        return build_result("fail", product_id, rule_hits, ...)  # 直接 fail

    # Step 2: 产品归属 + 冲突检查
    router = ProductRouter()
    product_result = router.route(all_text)
    conflict_hits = ConflictChecker().check(product_result.product_id, all_text)
    if conflict_hits:
        rule_hits.extend(conflict_hits)
        if any(h.severity in ("critical", "high") for h in conflict_hits):
            return build_result("fail", product_result.product_id, rule_hits, ...)

    # Step 3: LLM 复核
    needs_llm = (
        product_result.ambiguous
        or any(h.action == "warn" for h in rule_hits)
        or product_result.confidence < 0.8
    )
    if not needs_llm and not rule_hits:
        return build_result("pass", product_result.product_id, [], ...)
    if not needs_llm and rule_hits:
        return build_result("fail", product_result.product_id, rule_hits, ...)

    llm_result = await LLMVerifier().verify(segments, product_result, rule_hits)
    return build_result(llm_result.status, product_result.product_id, llm_result.reasons, ...)
```

### V2 输出格式

```json
{
  "status": "pass | fail | warning | need_human_review",
  "product_id": "M5 | 85T | 80T Pro | unknown",
  "product_confidence": 0.95,
  "decision_source": "rule_engine | product_router | llm_verifier | human_review",
  "reasons": [
    {
      "rule_id": "85T_TERM_001",
      "type": "term_error",
      "severity": "high",
      "action": "fail",
      "detail": "术语错误：应为“活鳃叠片滤芯”，不应写作“活塞碟片滤芯”。",
      "matched_text": "活塞碟片滤芯",
      "correct_text": "活鳃叠片滤芯",
      "timestamp_sec": 23.0,
      "source": "ocr",
      "bbox": [120, 340, 480, 390]
    }
  ],
  "evidence": {
    "ocr_segments": []
  },
  "debug": {
    "matched_rules_count": 0,
    "llm_called": false,
    "ambiguous": false,
    "product_candidates": []
  }
}
```

### 测试用例

`knowledge/cases/` 下三类用例：

**positive_cases.json** — 应通过的 OCR 文本（不触发任何规则）：
```json
[
  {
    "case_id": "M5_POS_001",
    "product_id": "M5",
    "description": "M5 正确话术，包含所有必提项",
    "ocr_text": "...",
    "expected_status": "pass"
  }
]
```

**negative_cases.json** — 应拒绝的 OCR 文本：
```json
[
  {
    "case_id": "85T_NEG_001",
    "product_id": "85T",
    "description": "85T 术语错误：活塞碟片",
    "ocr_text": "...",
    "expected_rules": ["85T_TERM_001"]
  }
]
```

**regression_cases.json** — 历史修复回归用例。

### 验收标准

1. 系统不得引入 RAG、embedding、向量数据库
2. 品牌名错误必须由规则层直接判断，不经过 LLM
3. 常见术语错误必须由规则层直接判断
4. 产品归属明确时，不调用 LLM
5. 只有 ambiguous、warning、conflict 情况才调用 LLM
6. 所有 fail 结果必须有 rule_id、matched_text、timestamp_sec 和 explanation
7. 所有规则必须可测试（有对应 negative case）
8. Wiki 只负责维护知识，JSON/YAML 规则库才负责系统执行

### 文件迁移对照

| V1 文件 | V2 文件 | 说明 |
|---|---|---|
| `knowledge/products.json` | `knowledge/rules/products.json` | 重构为结构化规则格式 |
| `knowledge/errors.json` | `knowledge/rules/brand_errors.json` + `term_errors.json` | 拆分品牌名和术语 |
| — | `knowledge/rules/forbidden_claims.json` | 新增 |
| — | `knowledge/rules/must_mentions.json` | 新增 |
| — | `knowledge/rules/model_conflicts.json` | 新增 |
| — | `knowledge/wiki/products/M5.md` | 新增（维护层） |
| `app/services/rule_matcher.py` | `app/services/rule_engine.py` | 重构 |
| — | `app/services/text_normalizer.py` | 新增 |
| — | `app/services/product_router.py` | 新增 |
| — | `app/services/conflict_checker.py` | 新增 |
| `app/services/llm_judge.py` | `app/services/llm_verifier.py` | 重构 |
| `app/services/review.py` | `app/services/review.py` | 重写流水线 |

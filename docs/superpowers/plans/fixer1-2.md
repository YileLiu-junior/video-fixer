# fixer1-2: 全量重构 — 知识库 + 三层管线 + PaddleOCR

## 目标

将当前 V1 系统（DeepSeek-OCR + 规则匹配 → LLM 终判）重构为：
- **OCR 引擎**：DeepSeek-OCR → PaddleOCR
- **知识库**：Wiki/Markdown 维护层 + 可执行结构化规则库
- **审核管线**：三层判断 — RuleEngine → ProductRouter+ConflictChecker → LLMVerifier
- **规则驱动**，LLM 只处理模糊/冲突/警告情况

## 任务格式说明

每个任务都是一个独立、可执行的单元，包含以下字段：

| 字段 | 说明 |
|------|------|
| **目标** | 一句话描述这个任务要做什么 |
| **文件** | 需要创建/修改的文件路径列表 |
| **需求** | 具体实现要求，逐条列出 |
| **验收** | 如何验证任务完成 |

子 agent（Codex CLI）会拿到完整任务描述 + 项目上下文，独立完成编码、测试、自审。

## 执行方式

- **主 agent（我）**：负责任务分派、审核反馈、决策
- **子 agent**：使用 `/codex-agent` 编写代码
- **终止条件**：冒烟测试通过 **或** loop 已跑满 15 轮

## 约束

- 不引入 RAG、embedding、向量数据库
- 不引入开放式知识问答系统
- 品牌名错误/术语错误由规则层直接判断
- 产品归属明确时，不调用 LLM
- 所有 fail 结果必须有 rule_id、matched_text、timestamp_sec
- 所有规则必须有 rule_id，必须可测试

---

## 任务清单

### Task 1: 创建 Wiki 维护层 (knowledge/wiki/)

创建 Markdown 文件，给产品经理/运营维护用。程序不读取此目录。

**文件列表：**

1. `knowledge/wiki/products/M5.md` — M5 产品信息：全称、别名、卖点、禁用表达、常见错误、审核规范
2. `knowledge/wiki/products/85T.md` — 85T 产品信息
3. `knowledge/wiki/products/80T_Pro.md` — 80T Pro 产品信息
4. `knowledge/wiki/brand_rules.md` — 品牌名规范：韦思卡尔、杜邦陶氏等
5. `knowledge/wiki/term_rules.md` — 术语规范：活鳃叠片滤芯、净脏分离、载银抑菌母粒等
6. `knowledge/wiki/compliance_rules.md` — 合规规范：禁用语、必提项、型号区分
7. `knowledge/wiki/update_log.md` — 更新日志模板

**内容来源：** 从现有 `CLAUDE.md` 的产品对照表和命名规范要点中提取，转为自然语言描述。

**验收：** 所有 .md 文件创建完成，内容完整可读。

---

### Task 2: 创建可执行规则库 (knowledge/rules/)

创建结构化 JSON 规则文件，程序直接读取。

**规则 schema 通用字段：**
```json
{
  "rule_id": "string (唯一)",
  "product_id": "string | null (null 表示通用)",
  "scope_product": "string | null",
  "rule_type": "string (brand_error | term_error | forbidden_claim | must_mention | model_mismatch)",
  "correct_text": "string | null",
  "wrong_patterns": ["string"],
  "forbidden_patterns": ["string"],
  "required_patterns": ["string"],
  "allowed_patterns": ["string"],
  "match_mode": "exact | regex",
  "severity": "critical | high | medium | low | warning",
  "action": "fail | warn | info",
  "explanation": "string",
  "enabled": true
}
```

**文件列表与内容要求：**

1. **`knowledge/rules/products.json`**
   - 3 个产品定义：M5、85T、80T Pro
   - 每个产品含：id, full_name, aliases, discriminators (include/exclude), key_selling_points, exclusive_selling_points
   - M5 discriminators include: ["黑积木", "纯矿双饮", "RO膜", "弱碱", "净水器"]; exclude: ["反重力", "前置过滤器"]
   - 85T discriminators include: ["反重力", "前置过滤器", "15吨"]; exclude: ["净水器", "RO膜", "纯矿双饮"]
   - 80T Pro discriminators include: ["全自动", "反重力", "前置过滤器", "定时清洗"]; exclude: ["净水器", "RO膜"]
   - M5 exclusive_selling_points: ["杜邦陶氏RO膜", "母婴认证", "弱碱水", "纯矿双轨", "鲜矿水", "矿物质水"]
   - 85T exclusive_selling_points: ["水驱滤盾", "实时刮洗", "360°旋喷反冲洗", "疏水性抗污抑菌叠片滤芯"]
   - 80T Pro exclusive_selling_points: ["全自动", "定时清洗", "IPX5防水", "活鳃式叠片滤芯", "机身5级防水"]

2. **`knowledge/rules/brand_errors.json`**
   - 韦思卡尔 → wrong_patterns: ["威思卡尔", "维斯卡尔", "韦斯卡"]
   - 杜邦陶氏 → wrong_patterns: ["杜邦道氏", "杜邦涛氏", "杜邦陶式"]
   - 规则级别：critical, action: fail

3. **`knowledge/rules/term_errors.json`**
   - 85T 相关：活鳃叠片滤芯 → ["活塞碟片滤芯", "活腮叠片"]; 净脏分离 → ["净污分离"]
   - 80T Pro 相关：活鳃式叠片滤芯 → ["活塞碟片滤芯", "活腮式叠片"]
   - 通用：载银抑菌母粒 → ["载银抗菌母粒"]
   - 规则级别：high, action: fail

4. **`knowledge/rules/forbidden_claims.json`**
   - 85T: "包安装", "免费安装"；"杀菌率"
   - 80T Pro: "杀菌率", "直饮水"；"喝水的画面"（这个比较特殊，是画面违规，先作为文本规则）
   - M5: "矿泉水"（但允许"鲜矿水"、"矿物质水"）
   - M5: "cclc"（只说"母婴认证"）
   - 规则级别：high, action: fail

5. **`knowledge/rules/must_mentions.json`**
   - 85T 必提（至少提 1 个）：["15吨大通量", "水驱滤盾", "实时刮洗", "360°旋喷反冲洗", "疏水性抗污抑菌叠片滤芯"]
   - 80T Pro 必提：["IPX5防水效果", "全自动"]
   - 注意：must_mentions 的 action 为 warn（缺失不直接 fail）
   - 规则级别：medium, action: warn

6. **`knowledge/rules/model_conflicts.json`**
   - 85T 视频中出现 M5 卖点（RO膜、母婴认证、弱碱水、纯矿双轨等）→ conflict
   - 80T Pro 视频中出现 M5 卖点 → conflict
   - M5 视频中出现前置过滤器卖点 → conflict
   - 规则级别：high, action: fail

7. **`knowledge/rules/rule_index.json`** — 汇总所有规则的索引，含 rule_id、rule_type、product_id、severity、action

**验收：** 所有 JSON 文件创建完成，格式 valid，规则完整覆盖现有 knowledge 内容。

---

### Task 3: TextNormalizer 模块

`app/services/text_normalizer.py`

**功能：** OCR 文本清洗归一化

**类设计：**
```python
class TextNormalizer:
    @staticmethod
    def normalize(text: str) -> str
        # 全角英数字→半角
        # 全角空格→半角
        # 多个空格→一个空格
        # 全角标点→半角（中文句号、逗号等保留）
        # 数字归一化（如 ３→3）
        # 去除首尾空白
        # 返回清洗后文本

    def normalize_segments(self, segments: list[TextSegment]) -> list[TextSegment]
        # 对每个 segment.text 调用 normalize()
        # 返回新的 segments 列表（不修改原对象）
```

**测试：**
- 全角数字 "１２３" → "123"
- 全角字母 "ＡＢＣ" → "ABC"
- 全角空格 "test  text" → "test text"
- 混合内容 "hello，world" → "hello,world"（逗号半角化）
- 中文句号保留

---

### Task 4: RuleEngine 模块

`app/services/rule_engine.py`

**依赖：** Task 2 完成（规则 JSON 文件存在）

**功能：** 加载规则、执行匹配、输出 RuleHit

**数据结构：**
```python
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
```

**类设计：**
```python
class RuleEngine:
    def __init__(self, rules_dir: str = "knowledge/rules")
        # 构造函数只初始化，不加载

    def load_rules(self) -> None
        # 加载 knowledge/rules/ 下所有 JSON 规则文件
        # 解析 rule_index.json 获取所有规则的元信息
        # 按 rule_type 分类存储

    def evaluate(self, segments: list[TextSegment]) -> list[RuleHit]
        # 对 segments 的 text 执行所有启用的规则匹配
        # exact match: text 包含 wrong_pattern / forbidden_pattern
        # regex match: re.search 匹配
        # required_patterns check: 检查 required_pattern 是否都出现
        # 每个命中记录对应的 timestamp_sec、source、bbox

    def evaluate_text(self, text: str) -> list[RuleHit]
        # 对纯文本执行匹配（无时间戳信息）

    @staticmethod
    def has_action(hits: list[RuleHit], actions: set[str]) -> bool
        # 检查命中的规则是否包含指定的 action
```

**加载逻辑：**
- 按 rule_type 分组：brand_errors → brand_errors.json, term_errors → term_errors.json
- 每个规则对象存为 dict，enabled=false 的跳过
- 缓存规则（functools.lru_cache）

**匹配逻辑：**
- wrong_patterns: 文本中包含任一 pattern 则命中
- forbidden_patterns: 文本中包含任一 pattern 则命中
- required_patterns: required_patterns 中有任一未命中 → 生成 missing 类型的 hit
- match_mode=exact: `pattern in text`
- match_mode=regex: `re.search(pattern, text)`

**测试：**
- 已知品牌错误文本 → 命中对应 rule_id
- 已知术语错误文本 → 命中对应 rule_id
- 无错误文本 → 无命中
- 禁用词文本 → 命中对应 rule_id
- must_mention 缺失 → 生成 missing 类型的 hit

---

### Task 5: ProductRouter 模块

`app/services/product_router.py`

**依赖：** Task 2 完成（products.json 存在）

**功能：** 根据 OCR 文本判断视频所属产品

**数据结构：**
```python
@dataclass
class ProductRouteResult:
    product_id: str | None
    confidence: float  # 0.0 - 1.0
    matched_signals: list[str]
    ambiguous_candidates: list[str]
```

**类设计：**
```python
class ProductRouter:
    def __init__(self, products_path: str = "knowledge/rules/products.json")

    def route(self, all_text: str) -> ProductRouteResult
        # 1. 检查 full_name 是否出现 → 直接确定，confidence=1.0
        # 2. 检查 aliases 是否出现 → 每个命中加分
        # 3. 检查 discriminators.include → 每个命中加分
        # 4. 检查 discriminators.exclude → 每个命中减分
        # 5. 计算最终分值 → 归一化到 0-1
        # 6. max_score > 0.6 → 确定归属
        # 7. 最高分与第二高分差距 < 0.15 → ambiguous
        # 8. 所有分数 < 0.2 → unknown
```

**打分规则：**
- full_name 命中：+50 分
- alias 命中：+30 分/个
- discriminator.include 命中：+15 分/个
- discriminator.exclude 命中：-20 分/个
- 总分归一化到 0-1（除以最高可能分）
- confidence = max(0, min(1, normalized_score))

**测试：**
- 文本包含"黑积木3.0" → product_id=M5, confidence>0.6
- 文本包含"反重力前置过滤器 15吨" → product_id=85T, confidence>0.6
- 文本包含"全自动 反重力" → product_id=80T Pro, confidence>0.6
- 文本同时包含净水和前置卖点 → ambiguous
- 无产品相关文本 → unknown

---

### Task 6: ConflictChecker 模块

`app/services/conflict_checker.py`

**依赖：** Task 2 完成（model_conflicts.json + products.json 存在）

**功能：** 检查当前产品文本中是否混入其他产品的独有卖点

**类设计：**
```python
class ConflictChecker:
    def __init__(self, conflicts_path: str = "knowledge/rules/model_conflicts.json")

    def check(self, product_id: str, all_text: str, segments: list[TextSegment]) -> list[RuleHit]
        # 加载 model_conflicts.json
        # 查找 product_a == product_id 的冲突规则
        # 对每个冲突规则，检查 conflict_patterns 是否在文本中出现
        # 命中 → 生成 model_mismatch 类型的 RuleHit
```

**测试：**
- 85T 文本中出现"RO膜" → 命中冲突规则
- M5 文本中出现"反重力" → 命中冲突规则
- 85T 纯正文本 → 无冲突命中

---

### Task 7: LLMVerifier 模块

`app/services/llm_verifier.py`

**依赖：** Task 2 完成（规则文件存在）

**功能：** 只对模糊/冲突/警告情况进行 LLM 复核

**数据结构：**
```python
@dataclass
class LLMResult:
    status: str  # "pass" | "fail" | "warning" | "need_human_review"
    reasons: list[RuleHit]
    llm_called: bool
```

**类设计：**
```python
class LLMVerifier:
    def __init__(self, rules_dir: str = "knowledge/rules")

    async def verify(
        self,
        segments: list[TextSegment],
        product_route: ProductRouteResult,
        rule_hits: list[RuleHit],
    ) -> LLMResult
        # 1. 构建结构化输入：
        #    - OCR 文本摘要（去重合并）
        #    - 产品归属信息（product_id, confidence, candidates）
        #    - 已命中规则列表（rule_id, detail, severity）
        #    - 相关产品规则摘要（rule_id, pattern, action）
        # 2. 调用 LLM
        # 3. 解析 JSON 输出
        # 4. 如果 LLM 输出格式错误或证据不足 → need_human_review
```

**LLM 系统提示要求：**
- LLM 不能引入规则库之外的审核标准
- LLM 不能替代规则引擎做主判断
- LLM 输出必须是 JSON 格式
- LLM 只能对 ambiguous/warning/conflict 给出判断
- 证据不足时必须输出 need_human_review

**测试：**
- 清晰正确的文本 → pass
- 模糊但无明确违规 → warning 或 pass
- 证据不足 → need_human_review

---

### Task 8: 重写 Review Pipeline

`app/services/review.py` — 重写 `run_review()`

**依赖：** Task 3-7 全部完成

**功能：** 组装三层审核管线

**流程：**
```python
async def run_review(video_path: str) -> dict:
    # 0. OCR 提取
    segments = await OCRExtractor().extract(video_path)

    # 0.5 文本归一化
    normalizer = TextNormalizer()
    segments = normalizer.normalize_segments(segments)
    all_text = "\n".join(s.text for s in segments if s.text.strip())

    # 1. RuleEngine
    rule_engine = RuleEngine()
    rule_engine.load_rules()
    rule_hits = rule_engine.evaluate(segments)

    # critical/high → 直接 fail
    if any(h.action == "fail" for h in rule_hits if h.severity in ("critical", "high")):
        return build_response("fail", None, rule_hits, "rule_engine")

    # 2. ProductRouter + ConflictChecker
    router = ProductRouter()
    product_result = router.route(all_text)
    conflict_checker = ConflictChecker()
    conflict_hits = conflict_checker.check(product_result.product_id, all_text, segments)
    rule_hits.extend(conflict_hits)

    if any(h.action == "fail" for h in conflict_hits if h.severity in ("critical", "high")):
        return build_response("fail", product_result.product_id, rule_hits, "product_router")

    # 3. 决策是否调 LLM
    needs_llm = (
        product_result.product_id is None
        or product_result.confidence < 0.7
        or any(h.action in ("warn", "info") for h in rule_hits)
        or bool(conflict_hits)
    )

    if not needs_llm:
        status = "fail" if rule_hits else "pass"
        return build_response(status, product_result.product_id, rule_hits, "rule_engine")

    # 4. LLM 复核
    llm_result = await LLMVerifier().verify(segments, product_result, rule_hits)
    return build_response(
        llm_result.status,
        product_result.product_id,
        llm_result.reasons,
        "llm_verifier" if llm_result.llm_called else "rule_engine"
    )
```

**build_response 辅助函数：**
```python
def build_response(status, product_id, reasons, decision_source) -> dict
    # 按 V2 输出格式构造响应
```

**注意：** 必须保留现有 API 路由的兼容性（前端可能依赖旧字段）

---

### Task 9: 更新路由与输出格式

`app/routers/review.py` — 适配新输出

**变更：**
- POST /api/review 返回新格式
- 添加 decision_source、product_confidence、debug 字段
- 确保 reasons 中每个元素包含 rule_id、matched_text、timestamp_sec
- 确保 422/500 错误处理兼容

**不影响：** GET /api/ 首页路由不变

---

### Task 10: 更新前端

`app/templates/index.html`

**变更：**
1. 新增状态处理：warning、need_human_review
2. 新增结果显示：decision_source、product_confidence
3. 保持现有 pass/fail 样式不变，新增状态用新颜色（warning=橙色/黄色, need_human_review=紫色/灰色）
4. 模板中显示 rule_id

---

### Task 11: 创建测试用例

**文件：**

1. **`knowledge/cases/positive_cases.json`** — 至少 6 个应通过的案例（每个产品 2 个）
2. **`knowledge/cases/negative_cases.json`** — 至少 9 个应拒绝的案例（每个产品 3 个，覆盖 brand_error、term_error、forbidden_claim）
3. **`knowledge/cases/regression_cases.json`** — 至少 3 个回归案例

**每个用例格式：**
```json
{
  "case_id": "M5_POS_001",
  "product_id": "M5",
  "description": "M5 正确话术",
  "ocr_text": "...",
  "expected_status": "pass",
  "expected_rules": []
}
```

negative_cases 必须包含 expected_rules（预期的 rule_id 列表）。

---

### Task 12: 冒烟测试

`test_smoke.py` — 更新为新输出格式

**变更：**
1. 导入新的 `run_review`（位置不变，但内部已重构）
2. 打印新格式的所有字段
3. 增加 --case 参数支持：`python test_smoke.py --case M5_POS_001` 从 cases 加载文本测试
4. 增加 --list-cases 参数列出所有可用用例

**新增 `test_regression.py`：**
```python
# 加载 knowledge/cases/ 下的所有用例
# 对 positive_cases: 确认 status == "pass"
# 对 negative_cases: 确认 status == "fail" 且 reasons 包含 expected_rules
# 输出测试报告
```

---

### Task 13: OCR 引擎替换为 PaddleOCR

**目标：** 将 DeepSeek-OCR 替换为 PaddleOCR GPU 版（`paddlepaddle-gpu==3.3.0` + `paddleocr`）

**文件：** `app/extractors/ocr.py`、`app/config.py`、`.env`

**需求：**
1. 安装 paddlepaddle-gpu==3.3.0（百度源 `https://www.paddlepaddle.org.cn/packages/stable/cu126/`）和 paddleocr（`pip install paddleocr`）
2. 重写 `OCRExtractor` 类，保持 `TextExtractor` 接口不变：
   - `__init__`：初始化 PaddleOCR 引擎（`PaddleOCR(use_angle_cls=True, lang='ch', use_gpu=True)`）
   - `_ocr_frame(image_path, timestamp)`：用 PaddleOCR 识别单帧图片，返回 `TextSegment`
   - `extract(video_path)`：调用 `extract_frames` 抽帧，逐帧 OCR，去重合并
3. 去掉 `.env` 中的 `OCR_MODEL_PATH` 配置，增加 `OCR_ENGINE=paddle` 配置
4. `app/config.py` 相应调整配置项

**PaddleOCR 调用示例：**
```python
from paddleocr import PaddleOCR
ocr = PaddleOCR(use_angle_cls=True, lang='ch', use_gpu=True)
result = ocr.ocr(image_path, cls=True)
# result[0] 是识别结果列表，每个元素格式：
# [[x1,y1,x2,y2,x3,y3,x4,y4], (text, confidence)]
```

**注意：** PaddleOCR 返回的坐标是四点坐标 `[x1,y1,x2,y2,x3,y3,x4,y4]`，需要转为 `(x1,y1,x2,y2)` bbox 格式。

**验收：**
- `python -c "from paddleocr import PaddleOCR; PaddleOCR(use_angle_cls=True, lang='ch', use_gpu=True)"` 能正常初始化
- `OCRExtractor.extract(video_path)` 返回 `list[TextSegment]`
- `test_smoke.py "F:\Program Files\Video-fixer\test-videos\test.mp4"` 能跑通

---

## 执行顺序

```
Phase A: 知识库 + 规则文件（并行）
  Task 1 (Wiki) ─── 独立
  Task 2 (Rules JSON) ─── 独立

Phase B: 核心模块（并行，依赖 Task 2）
  Task 3 (TextNormalizer)
  Task 4 (RuleEngine)
  Task 5 (ProductRouter)
  Task 6 (ConflictChecker)
  Task 7 (LLMVerifier)

Phase C: 管线组装（串行）
  Task 8 (Review Pipeline) → Task 9 (Router Update) → Task 10 (Frontend)

Phase D: 测试 + OCR（可并行）
  Task 11 (Test Cases)
  Task 13 (PaddleOCR)

Phase E: 最终验证（串行）
  Task 12 (Smoke + Regression)
```

**并行建议：**
- 第一波（并行）：Task 1, Task 2
- 第二波（并行）：Task 3, Task 4, Task 5, Task 6, Task 7
- 第三波（串行）：Task 8 → Task 9 → Task 10
- 第四波（并行）：Task 11, Task 13
- 最终：Task 12 冒烟测试验证

## 终止条件

1. **冒烟测试通过** — `python test_smoke.py` 成功返回新格式结果  **或**
2. **loop 已达 15 轮** — 无论是否完成，强制终止并报告当前进度

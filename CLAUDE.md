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

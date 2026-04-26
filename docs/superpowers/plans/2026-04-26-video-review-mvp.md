# 视频审核系统 MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a web-based video review MVP that accepts a short video (20-70s), runs OCR to extract on-screen text, and returns "pass" or "fail" with specific reasons (brand error, typo, model mismatch).

**Architecture:** FastAPI backend serves a single HTMX page. Upload triggers FFmpeg frame extraction → DeepSeek-OCR → rule-based pre-check → DeepSeek LLM final judgment. Knowledge bases are static JSON files. A `TextExtractor` abstract interface decouples text extraction from the review pipeline for future ASR expansion.

**Tech Stack:** Python 3.10+, FastAPI, HTMX + Tailwind CSS (CDN), DeepSeek-OCR (local GPU via transformers), DeepSeek Chat API, FFmpeg

---

## File Structure

```
F:/Program Files/Video-fixer/        (project root)
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI app creation, lifespan, CORS, mount routers
│   ├── config.py                    # Settings from .env (paths, API keys, model config)
│   ├── routers/
│   │   ├── __init__.py
│   │   └── review.py                # POST /api/review — upload + trigger review
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── base.py                  # TextExtractor ABC, TextSegment, TextSource
│   │   └── ocr.py                   # OCRExtractor — DeepSeek-OCR model wrapper
│   ├── services/
│   │   ├── __init__.py
│   │   ├── video.py                 # FFmpeg frame extraction (1fps)
│   │   ├── review.py                # ReviewPipeline — orchestrates stage 1 + stage 2
│   │   ├── rule_matcher.py          # Stage 1: product detection, error KB matching, keyword pre-check
│   │   └── llm_judge.py             # Stage 2: DeepSeek Chat API call for final judgment
│   ├── knowledge/
│   │   ├── __init__.py
│   │   └── loader.py                # Load + cache knowledge JSON files
│   └── templates/
│       └── index.html               # Single-page UI — upload form + result display
├── knowledge/
│   ├── products.json                # Product knowledge base (manual maintenance)
│   └── errors.json                  # Error knowledge base (manual maintenance)
├── uploads/                         # Uploaded video files (gitignored)
├── frames/                          # Temporary frame output per review (gitignored)
├── CLAUDE.md
├── README.md
├── requirements.txt
└── .env
```

---

### Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `.env`
- Create: `app/__init__.py`
- Create: `app/config.py`
- Create: `app/main.py`
- Create (if missing at root): `.gitignore`

- [ ] **Step 1: Create `requirements.txt`**

```txt
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
python-multipart>=0.0.18
python-dotenv>=1.0.0
jinja2>=3.1.0
aiofiles>=24.0.0
transformers==4.46.3
torch>=2.6.0
torchvision>=0.21.0
accelerate>=1.0.0
openai>=1.0.0
```

- [ ] **Step 2: Create `.env`**

```
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_API_BASE=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
OCR_MODEL_PATH=deepseek-ai/DeepSeek-OCR
UPLOAD_DIR=uploads
FRAME_DIR=frames
```

- [ ] **Step 3: Create `app/__init__.py`** — empty file

- [ ] **Step 4: Create `app/config.py`**

```python
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_BASE = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

OCR_MODEL_PATH = os.getenv("OCR_MODEL_PATH", "deepseek-ai/DeepSeek-OCR")

UPLOAD_DIR = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
FRAME_DIR = BASE_DIR / os.getenv("FRAME_DIR", "frames")

UPLOAD_DIR.mkdir(exist_ok=True)
FRAME_DIR.mkdir(exist_ok=True)

# Allowed video extensions
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
# Max file size: 500MB
MAX_FILE_SIZE = 500 * 1024 * 1024
```

- [ ] **Step 5: Create `app/main.py`**

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import UPLOAD_DIR
from app.routers import review

app = FastAPI(title="视频审核系统", version="0.1.0")

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.include_router(review.router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
```

- [ ] **Step 6: Create root `.gitignore`**

```
# Secrets
.env

# Python
__pycache__/
*.py[cod]
*$py.class
.venv/
venv/
*.egg-info/

# Uploads & frames
uploads/
frames/

# IDE
.vscode/
.idea/
```

- [ ] **Step 7: Create `app/routers/__init__.py`**, `app/extractors/__init__.py`, `app/services/__init__.py`, `app/knowledge/__init__.py` — all empty files

- [ ] **Step 8: Commit**

```bash
git add -A
git commit -m "feat: scaffold project structure with FastAPI, config, deps"
```

---

### Task 2: Knowledge Base JSON Files

**Files:**
- Create: `knowledge/products.json`
- Create: `knowledge/errors.json`

- [ ] **Step 1: Create `knowledge/products.json`**

```json
{
  "products": [
    {
      "id": "M5",
      "full_name": "韦思卡尔黑积木3.0净水器",
      "aliases": ["黑积木3.0", "纯矿双饮净水器"],
      "key_selling_points": [
        "纯矿双轨，满足全家饮用需求，满足多场景用水需求",
        "RO反渗透技术，直饮水的核心保障",
        "杜邦陶氏RO膜，8年长效，一天不到3毛钱",
        "科学补充来自天然昆仑山的黄金元素——锂、锌、偏硅酸",
        "机身巧如积木，厨下好装，支持横、竖、躺多种安装方式",
        "母婴认证",
        "弱碱水"
      ],
      "rules": {
        "naming": {
          "correct_name": "韦思卡尔黑积木3.0净水器",
          "forbidden_terms": ["矿泉水"],
          "preferred_terms": ["鲜矿水", "矿物质水"]
        },
        "forbidden_claims": ["把产品和身体健康形成因果关系"],
        "must_mention": [],
        "common_errors": ["只说母婴认证即可，不能再说cclc"]
      }
    },
    {
      "id": "85T",
      "full_name": "韦思卡尔反重力前置过滤器",
      "aliases": ["反重力前置过滤器", "韦思卡反重力前置过滤器"],
      "key_selling_points": [
        "反重力倒置设计，净污分离",
        "升级15吨大流量，高峰期多点用水无压力",
        "升级疏水性活鳃叠片滤芯，含载银抑菌母粒不发黄不堵塞，终身免更换",
        "25微米级过滤精度",
        "水驱滤盾实时刮洗，360度旋转反冲洗"
      ],
      "rules": {
        "naming": {
          "correct_name": "韦思卡尔反重力前置过滤器",
          "forbidden_terms": ["活塞碟片", "净污分离"],
          "preferred_terms": ["活鳃叠片滤芯", "净脏分离", "载银抑菌母粒"]
        },
        "forbidden_claims": ["包安装", "杀菌率"],
        "must_mention": [
          "15吨大通量，全家多点用水无压力",
          "水驱滤盾实时刮洗+360°旋喷反冲洗，避免杂质附着，减少细菌滋生",
          "疏水性抗污抑菌叠片滤芯，25微米过滤精度"
        ]
      }
    },
    {
      "id": "80T Pro",
      "full_name": "韦思卡尔全自动反重力前置过滤器",
      "aliases": ["全自动反重力前置过滤器"],
      "key_selling_points": [
        "全自动设计，定时自动清洗（4档可调）",
        "反重力设计，净污分离，没有二次污染",
        "活鳃式叠片滤芯，过滤精度25微米，远超行业均值，滤芯终生免拆洗",
        "15吨大流量，高峰期多点用水无压力",
        "可过滤泥沙铁锈虫卵绿藻等"
      ],
      "rules": {
        "naming": {
          "correct_name": "韦思卡尔全自动反重力前置过滤器",
          "forbidden_terms": [],
          "preferred_terms": ["活鳃式叠片滤芯"]
        },
        "forbidden_claims": ["杀菌率", "直饮水", "喝水的画面"],
        "must_mention": ["IPX5防水效果，机身5级防水效果", "全自动", "支持安装前做打压测试"]
      }
    }
  ]
}
```

- [ ] **Step 2: Create `knowledge/errors.json`**

```json
{
  "brand_errors": {
    "韦思卡尔": ["威思卡尔", "维斯卡尔", "韦斯卡", "维斯卡尔"],
    "杜邦陶氏": ["杜邦道氏", "杜邦涛氏", "杜邦陶式"]
  },
  "term_errors": {
    "活鳃叠片滤芯": ["活塞碟片滤芯", "活腮叠片"],
    "活鳃式叠片滤芯": ["活塞碟片滤芯", "活腮式叠片"],
    "净脏分离": ["净污分离"],
    "载银抑菌母粒": ["载银抗菌母粒"]
  }
}
```

- [ ] **Step 3: Commit**

```bash
git add knowledge/
git commit -m "feat: add product and error knowledge bases as JSON"
```

---

### Task 3: TextExtractor Abstraction (Interface Layer)

**Files:**
- Create: `app/extractors/base.py`

- [ ] **Step 1: Create `app/extractors/base.py`**

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum


class TextSource(Enum):
    OCR = "ocr"
    ASR = "asr"


@dataclass
class TextSegment:
    source: TextSource
    text: str
    timestamp_sec: float
    confidence: float
    bbox: tuple[float, float, float, float] | None = None
    speaker: str | None = None
    duration_sec: float | None = None


class TextExtractor(ABC):
    @abstractmethod
    async def extract(self, video_path: str) -> list[TextSegment]:
        ...
```

- [ ] **Step 2: Commit**

```bash
git add app/extractors/base.py
git commit -m "feat: add TextExtractor ABC and TextSegment data model"
```

---

### Task 4: FFmpeg Frame Extraction Service

**Files:**
- Create: `app/services/video.py`

- [ ] **Step 1: Create `app/services/video.py`**

```python
import asyncio
import shutil
from pathlib import Path

from app.config import FRAME_DIR


async def extract_frames(
    video_path: str,
    output_dir: str | None = None,
    fps: float = 1.0,
) -> list[str]:
    """Extract frames from video at given fps using FFmpeg.

    Returns sorted list of frame file paths.
    """
    if output_dir is None:
        output_dir = str(FRAME_DIR / Path(video_path).stem)

    out = Path(output_dir)
    if out.exists():
        shutil.rmtree(str(out))
    out.mkdir(parents=True, exist_ok=True)

    output_pattern = str(out / "frame_%04d.jpg")

    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vf", f"fps={fps}",
        "-qscale:v", "2",       # high quality JPEG
        "-y",                    # overwrite output
        output_pattern,
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()

    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {stderr.decode(errors='replace')}")

    frame_files = sorted(out.iterdir(), key=lambda p: int(p.stem.split("_")[1]))
    return [str(f) for f in frame_files]


async def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using FFprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "csv=p=0",
        video_path,
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    return float(stdout.decode().strip())
```

- [ ] **Step 2: Commit**

```bash
git add app/services/video.py
git commit -m "feat: add FFmpeg frame extraction and duration probe"
```

---

### Task 5: Knowledge Base Loader

**Files:**
- Create: `app/knowledge/loader.py`

- [ ] **Step 1: Create `app/knowledge/loader.py`**

```python
import json
import functools
from pathlib import Path

from app.config import BASE_DIR


@functools.lru_cache(maxsize=1)
def load_products() -> dict:
    path = BASE_DIR / "knowledge" / "products.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=1)
def load_errors() -> dict:
    path = BASE_DIR / "knowledge" / "errors.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)
```

- [ ] **Step 2: Commit**

```bash
git add app/knowledge/loader.py
git commit -m "feat: add knowledge base JSON loader with caching"
```

---

### Task 6: OCRExtractor Implementation

**Files:**
- Create: `app/extractors/ocr.py`

- [ ] **Step 1: Create `app/extractors/ocr.py`**

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import torch
from transformers import AutoModel, AutoTokenizer

from app.config import OCR_MODEL_PATH
from app.extractors.base import TextExtractor, TextSegment, TextSource


class OCRExtractor(TextExtractor):
    """Extract on-screen text from video frames using DeepSeek-OCR."""

    def __init__(self, model_path: str = OCR_MODEL_PATH):
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._model_path = model_path
        self._model = None
        self._tokenizer = None

    def _load_model(self):
        if self._model is not None:
            return
        self._tokenizer = AutoTokenizer.from_pretrained(
            self._model_path, trust_remote_code=True
        )
        self._model = AutoModel.from_pretrained(
            self._model_path,
            _attn_implementation="flash_attention_2",
            trust_remote_code=True,
            use_safetensors=True,
        )
        self._model = self._model.eval().cuda().to(torch.bfloat16)

    def _ocr_frame(self, image_path: str, timestamp: float) -> TextSegment:
        self._load_model()
        prompt = "<image>\n<|grounding|>OCR this image."
        res = self._model.infer(
            self._tokenizer,
            prompt=prompt,
            image_file=image_path,
            output_path="",
            base_size=1024,
            image_size=640,
            crop_mode=True,
            save_results=False,
            test_compress=False,
        )
        text = res.strip() if isinstance(res, str) else str(res)
        return TextSegment(
            source=TextSource.OCR,
            text=text,
            timestamp_sec=timestamp,
            confidence=1.0,
        )

    async def extract(self, video_path: str) -> list[TextSegment]:
        """Extract text from every frame. video_path points to a directory of frame images."""
        from app.services.video import extract_frames

        frame_paths = await extract_frames(video_path, fps=1.0)

        loop = asyncio.get_running_loop()
        tasks = []
        for fp in frame_paths:
            stem = Path(fp).stem  # frame_0001
            # Parse timestamp: frame_NNNN → NNNN - 1 → seconds at 1fps
            frame_index = int(stem.split("_")[1]) - 1
            timestamp = float(frame_index)
            tasks.append(
                loop.run_in_executor(self._executor, self._ocr_frame, fp, timestamp)
            )

        segments = await asyncio.gather(*tasks)

        # Deduplicate: merge consecutive frames with identical text
        merged: list[TextSegment] = []
        for seg in segments:
            if merged and merged[-1].text == seg.text:
                continue
            merged.append(seg)

        return merged
```

- [ ] **Step 2: Commit**

```bash
git add app/extractors/ocr.py
git commit -m "feat: add OCRExtractor with DeepSeek-OCR integration and dedup"
```

---

### Task 7: Rule Matcher (Stage 1)

**Files:**
- Create: `app/services/rule_matcher.py`

- [ ] **Step 1: Create `app/services/rule_matcher.py`**

```python
import re
from app.extractors.base import TextSegment
from app.knowledge.loader import load_products, load_errors


def detect_product(all_text: str) -> str | None:
    """Auto-detect which product the video is about by matching product names/aliases."""
    products = load_products()
    for product in products["products"]:
        names_to_check = [product["full_name"]] + product["aliases"]
        for name in names_to_check:
            if name in all_text:
                return product["id"]
    return None


def check_brand_errors(all_text: str) -> list[dict]:
    """Check for brand/name errors using the error knowledge base."""
    errors = load_errors()
    reasons = []
    for correct_name, wrong_names in errors.get("brand_errors", {}).items():
        for wrong in wrong_names:
            if wrong in all_text:
                reasons.append({
                    "type": "brand_error",
                    "detail": f"品牌名/产品名错误："{wrong}"应为"{correct_name}"",
                    "matched_text": wrong,
                })
    return reasons


def check_term_errors(all_text: str) -> list[dict]:
    """Check for terminology errors using the error knowledge base."""
    errors = load_errors()
    reasons = []
    for correct_term, wrong_terms in errors.get("term_errors", {}).items():
        for wrong in wrong_terms:
            if wrong in all_text:
                reasons.append({
                    "type": "typo",
                    "detail": f"术语错误："{wrong}"应为"{correct_term}"",
                    "matched_text": wrong,
                })
    return reasons


def check_forbidden_terms(all_text: str, product_id: str | None) -> list[dict]:
    """Check for forbidden terms specific to the detected product."""
    if product_id is None:
        return []
    products = load_products()
    reasons = []
    for product in products["products"]:
        if product["id"] != product_id:
            continue
        forbidden = product["rules"].get("forbidden_claims", [])
        naming = product["rules"].get("naming", {})
        forbidden += naming.get("forbidden_terms", [])
        for term in forbidden:
            if term in all_text:
                reasons.append({
                    "type": "typo" if term in naming.get("forbidden_terms", []) else "model_mismatch",
                    "detail": f"包含违规表述："{term}"",
                    "matched_text": term,
                })
    return reasons


def run_rule_match(all_text: str) -> tuple[str | None, list[dict]]:
    """Run all rule-based checks. Returns (detected_product_id, list_of_reasons)."""
    product_id = detect_product(all_text)
    reasons = []
    reasons.extend(check_brand_errors(all_text))
    reasons.extend(check_term_errors(all_text))
    if product_id:
        reasons.extend(check_forbidden_terms(all_text, product_id))
    return product_id, reasons
```

- [ ] **Step 2: Commit**

```bash
git add app/services/rule_matcher.py
git commit -m "feat: add rule matcher for brand/term/forbidden checks"
```

---

### Task 8: LLM Judge (Stage 2)

**Files:**
- Create: `app/services/llm_judge.py`

- [ ] **Step 1: Create `app/services/llm_judge.py`**

```python
from openai import AsyncOpenAI

from app.config import DEEPSEEK_API_KEY, DEEPSEEK_API_BASE, DEEPSEEK_MODEL

SYSTEM_PROMPT = """你是一个视频审核助手。你的任务是判断视频画面OCR识别出的文字是否存在以下问题：

1. **品牌名错误**：品牌名/产品名写错了
2. **常规错字**：通用错别字、术语书写错误
3. **型号信息匹配错误**：A产品的视频中错用了B产品的卖点信息

请根据以下产品知识库和OCR识别文本，输出审核结果。"""


async def llm_judge(
    all_text: str,
    product_id: str | None,
    products_json: str,
    errors_json: str,
) -> list[dict]:
    """Call DeepSeek API to perform final judgment.

    Returns list of reasons (empty list = pass).
    """
    client = AsyncOpenAI(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_API_BASE,
    )

    user_prompt = f"""## 产品知识库
{products_json}

## 错误知识库
{errors_json}

## 检测到的产品归属
{"自动检测为：" + product_id if product_id else "未能自动检测产品归属"}

## OCR识别的视频文字内容
{all_text}

请判断以上OCR文字内容是否存在：
1. 品牌名错误
2. 常规错字
3. 型号信息匹配错误

如果存在多个问题，请全部列出。
如果没有任何问题，请只输出：通过

请按以下JSON格式输出（不要包含其他内容）：
```json
{{
  "status": "pass" 或 "fail",
  "reasons": [
    {{
      "type": "brand_error" | "typo" | "model_mismatch",
      "detail": "具体描述",
      "matched_text": "OCR中对应的原文"
    }}
  ]
}}
```"""

    resp = await client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
        max_tokens=2000,
    )

    content = resp.choices[0].message.content or ""
    # Parse JSON from response (handle markdown code fences)
    import json
    import re

    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
    if json_match:
        content = json_match.group(1).strip()

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        return [{"type": "typo", "detail": f"LLM响应解析失败：{content[:200]}", "matched_text": ""}]

    if result.get("status") == "pass":
        return []
    return result.get("reasons", [])
```

- [ ] **Step 2: Commit**

```bash
git add app/services/llm_judge.py
git commit -m "feat: add DeepSeek LLM judge for final review stage"
```

---

### Task 9: Review Pipeline Orchestrator

**Files:**
- Create: `app/services/review.py`

- [ ] **Step 1: Create `app/services/review.py`**

```python
import json
from pathlib import Path

from app.extractors.base import TextSegment, TextSource
from app.extractors.ocr import OCRExtractor
from app.knowledge.loader import load_products, load_errors
from app.services.rule_matcher import run_rule_match
from app.services.llm_judge import llm_judge


def _merge_segments(segments: list[TextSegment]) -> str:
    """Merge all text segments into a single deduplicated string."""
    seen = set()
    parts = []
    for seg in segments:
        text = seg.text.strip()
        if text and text not in seen:
            seen.add(text)
            parts.append(text)
    return "\n".join(parts)


async def run_review(video_path: str) -> dict:
    """Run full review pipeline on a video file.

    Returns:
        {
            "status": "pass" | "fail",
            "product_id": "M5" | "85T" | "80T Pro" | None,
            "reasons": [...]
        }
    """
    # Step 1: Extract text via OCR
    extractor = OCRExtractor()
    segments = await extractor.extract(video_path)
    all_text = _merge_segments(segments)

    # Step 2: Rule-based pre-check (Stage 1)
    product_id, rule_reasons = run_rule_match(all_text)

    # If rule matcher already found serious errors, skip LLM for speed
    # (brand_errors are definitive — term errors may need LLM confirmation)
    has_definitive_brand_error = any(
        r["type"] == "brand_error" for r in rule_reasons
    )
    if has_definitive_brand_error:
        return {
            "status": "fail",
            "product_id": product_id,
            "reasons": rule_reasons,
        }

    # Step 3: LLM final judgment (Stage 2)
    products_json = json.dumps(load_products(), ensure_ascii=False, indent=2)
    errors_json = json.dumps(load_errors(), ensure_ascii=False, indent=2)
    llm_reasons = await llm_judge(all_text, product_id, products_json, errors_json)

    all_reasons = rule_reasons + llm_reasons

    if not all_reasons:
        return {
            "status": "pass",
            "product_id": product_id,
            "reasons": [],
        }

    return {
        "status": "fail",
        "product_id": product_id,
        "reasons": all_reasons,
    }
```

- [ ] **Step 2: Commit**

```bash
git add app/services/review.py
git commit -m "feat: add review pipeline orchestrator (rule matcher + LLM judge)"
```

---

### Task 10: Upload & Review API Endpoint

**Files:**
- Create: `app/routers/review.py`

- [ ] **Step 1: Create `app/routers/review.py`**

```python
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, Request
from fastapi.responses import HTMLResponse

from app.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from app.services.review import run_review

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main page."""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse("index.html", {"request": request})


@router.post("/review")
async def review_video(file: UploadFile = File(...)):
    """Upload a video and trigger the review pipeline."""
    # Validate extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件格式: {ext}，支持: {', '.join(ALLOWED_EXTENSIONS)}")

    # Save uploaded file
    file_id = uuid4().hex
    save_path = UPLOAD_DIR / f"{file_id}{ext}"
    with open(save_path, "wb") as f:
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            save_path.unlink(missing_ok=True)
            raise HTTPException(400, "文件大小超过限制（最大500MB）")
        f.write(content)

    try:
        result = await run_review(str(save_path))
    finally:
        # Clean up uploaded file after review
        save_path.unlink(missing_ok=True)

    return result
```

- [ ] **Step 2: Create `app/templates/` directory**

Ensure the directory exists:
```bash
mkdir -p "F:/Program Files/Video-fixer/app/templates"
```

- [ ] **Step 3: Commit**

```bash
git add app/routers/review.py
git commit -m "feat: add video upload and review API endpoint"
```

---

### Task 11: Frontend Page (HTMX + Tailwind)

**Files:**
- Create: `app/templates/index.html`

- [ ] **Step 1: Create `app/templates/index.html`**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>视频审核系统</title>
    <script src="https://unpkg.com/htmx.org@2.0.4"></script>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-50 min-h-screen">
    <div class="max-w-2xl mx-auto py-12 px-4">
        <h1 class="text-3xl font-bold text-gray-900 mb-2">视频审核系统</h1>
        <p class="text-gray-500 mb-8">上传短视频，自动检测画面文字中的品牌名错误、错字和型号信息错配</p>

        <!-- Upload Form -->
        <form hx-post="/api/review"
              hx-target="#result"
              hx-indicator="#spinner"
              hx-encoding="multipart/form-data"
              class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6"
              enctype="multipart/form-data">
            <label class="block mb-4">
                <span class="text-sm font-medium text-gray-700 mb-1 block">选择视频文件（20-70秒，MP4/MOV/AVI/MKV/WEBM）</span>
                <input type="file" name="file" accept="video/*"
                       class="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4
                              file:rounded-lg file:border-0 file:text-sm file:font-semibold
                              file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100
                              cursor-pointer">
            </label>
            <button type="submit"
                    class="w-full bg-blue-600 text-white py-2.5 px-4 rounded-lg font-medium
                           hover:bg-blue-700 transition-colors disabled:opacity-50">
                开始审核
            </button>
            <div id="spinner" class="hidden text-center text-gray-500 mt-3">
                <svg class="animate-spin inline-block h-5 w-5 mr-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                正在审核中，请稍候...
            </div>
        </form>

        <!-- Result Area -->
        <div id="result"></div>
    </div>
</body>
</html>
```

- [ ] **Step 2: Commit**

```bash
git add app/templates/index.html
git commit -m "feat: add HTMX + Tailwind frontend page"
```

---

### Task 12: Integration Test (Manual)

Since DeepSeek-OCR requires GPU, automated CI testing isn't practical. This task provides a manual smoke test.

- [ ] **Step 1: Create a helper script `test_smoke.py`**

```python
"""Smoke test: run review pipeline on a test video.
Usage: python test_smoke.py path/to/test_video.mp4
"""
import asyncio
import sys
from app.services.review import run_review


async def main():
    video_path = sys.argv[1]
    result = await run_review(video_path)
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Verify app starts without errors**

```bash
cd "F:/Program Files/Video-fixer"
python -c "from app.main import app; print('App loaded OK')"
```

Expected: `App loaded OK`

- [ ] **Step 3: Start dev server**

```bash
cd "F:/Program Files/Video-fixer"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- [ ] **Step 4: Manual test via browser**

Open `http://localhost:8000/api/`, upload a test video, verify result displays.

- [ ] **Step 5: Commit**

```bash
git add test_smoke.py
git commit -m "test: add smoke test script for local manual testing"
```

---

## Self-Review

### Spec Coverage
- ✅ OCR engine: DeepSeek-OCR (Task 6 OCRExtractor)
- ✅ Product KB: JSON (Task 2 products.json)
- ✅ Error KB: JSON (Task 2 errors.json)
- ✅ Auto product detection (Task 7 rule_matcher.detect_product)
- ✅ Three reason types: brand_error / typo / model_mismatch (Task 7 + Task 8)
- ✅ Mixed review: rule + LLM (Task 9 review pipeline)
- ✅ FFmpeg 1fps frame extraction (Task 4)
- ✅ TextExtractor abstraction for future ASR (Task 3)
- ✅ FastAPI + HTMX + Tailwind frontend (Task 10 + Task 11)
- ✅ MVP scope: no batch upload, no history, no auth

### Placeholder Check
- No TBD, TODO, or vague descriptions
- Every code block is complete and self-contained
- All file paths are exact

### Type Consistency
- `TextSource.OCR` / `TextSource.ASR` used consistently
- `TextSegment` fields match across extractors, pipeline, and output
- Review output dict format matches CLAUDE.md spec

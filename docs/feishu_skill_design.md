# Feishu Skill Design

## Goal

Expose the existing AI video audit system as a Feishu CLI/Skill callable service. The Skill only orchestrates knowledge sync, audit triggering, result lookup, and Feishu writeback. OCR, ASR, frame extraction, rules, and LLM checks remain inside `app/services`.

## Added Modules

- `app/services/feishu/feishu_client.py`: mock Feishu client with stable method names for later real API replacement.
- `app/services/feishu/kb_sync.py`: parses mock Feishu document content and merges it into local `knowledge/`.
- `app/services/feishu/audit_service.py`: adapter that returns the unified Skill audit report shape.
- `app/runtime_check.py`: validates and reports the Python/conda runtime used by the service.
- `app/routers/feishu_skill.py`: FastAPI endpoints under `/feishu-skill`.
- `scripts/run_api.ps1`: starts the API with the pinned `llm-pytorch310` interpreter.
- `skills/feishu-video-audit/`: Feishu CLI/Agent skill instructions and endpoint metadata.

## API

### Runtime Health

```bash
curl "http://127.0.0.1:8000/feishu-skill/health"
```

Returns the active Python executable, expected conda environment, dependency status, and whether the service is running in the pinned runtime.

### Sync Knowledge

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/sync-kb" \
  -H "Content-Type: application/json" \
  -d '{"doc_token":"mock_doc_token"}'
```

Writes parsed mock Feishu content to:

- `knowledge/wiki/products/feishu_*.md`
- `knowledge/rules/feishu_*.json`
- `knowledge/cases/feishu_*.json`

The sync layer writes Feishu-sourced files with a `feishu_` prefix so existing hand-maintained knowledge files are not overwritten during the mock phase.

### Upload And Audit Video

This is the user-facing path. Users upload a video from the web/client instead of typing a server-local path.

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/upload-video" \
  -F "file=@test-videos/test.mp4" \
  -F "product_id=M5" \
  -F "doc_token=mock_report_doc" \
  -F "bitable_app_token=mock_base_app" \
  -F "table_id=mock_table"
```

### Audit Existing Video Reference

This endpoint is for internal or debug calls where the server already has a local file path or mock reference.

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/audit-video" \
  -H "Content-Type: application/json" \
  -d '{
    "video_url":"mock://demo-video.mp4",
    "product_id":"M5",
    "doc_token":"mock_report_doc",
    "bitable_app_token":"mock_base_app",
    "table_id":"mock_table"
  }'
```

Returns:

```json
{
  "task_id": "",
  "status": "pass/failed/running",
  "product_id": "",
  "issues": [
    {
      "type": "错别字/品牌错误/卖点缺失/BGM缺失/客户要求未体现/删除项未删除",
      "time": "00:12",
      "source": "OCR/ASR/规则库/LLM",
      "content": "",
      "suggestion": ""
    }
  ],
  "summary": "",
  "feishu_written": true
}
```

### Query Result

```bash
curl "http://127.0.0.1:8000/feishu-skill/result/{task_id}"
```

The current implementation stores task results in memory.

## Start Service

Recommended:

```powershell
.\scripts\run_api.ps1
```

This script uses:

```text
E:\NewApplication\CodeToRun\condaEnv\llm-pytorch310\python.exe
```

It sets `REQUIRED_CONDA_ENV=llm-pytorch310`, `REQUIRED_PYTHON_EXE`, and `ENFORCE_RUNTIME_ENV=1` before starting Uvicorn. If the service is started from a different environment while enforcement is enabled, startup fails immediately.

Manual fallback:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Environment

```env
FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_BASE_URL=https://open.feishu.cn/open-apis
FEISHU_SKILL_REAL_AUDIT=0
OCR_ENGINE=aistudio_vl
AISTUDIO_OCR_TOKEN=
AISTUDIO_OCR_JOB_URL=https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
AISTUDIO_OCR_MODEL=PaddleOCR-VL-1.5
AISTUDIO_OCR_POLL_INTERVAL=5
AISTUDIO_OCR_TIMEOUT=300
REQUIRED_CONDA_ENV=llm-pytorch310
REQUIRED_PYTHON_EXE=E:\NewApplication\CodeToRun\condaEnv\llm-pytorch310\python.exe
ENFORCE_RUNTIME_ENV=0
```

`FEISHU_SKILL_REAL_AUDIT=0` keeps Skill calls on the mock adapter. Set it to `1` only when passing a local video path and allowing the existing heavy audit pipeline to run.

Use `ENFORCE_RUNTIME_ENV=1` in production or scripts. Keep it `0` for tests or tooling that only imports modules.

## PaddleOCR-VL-1.5 on AIStudio

Use `OCR_ENGINE=aistudio_vl` to call the AIStudio PaddleOCR-VL-1.5 asynchronous OCR API with `AISTUDIO_OCR_TOKEN`.

The extractor flow is:

1. Extract video frames locally at 1 FPS.
2. Submit each frame to `POST /api/v2/ocr/jobs`.
3. Poll `GET /api/v2/ocr/jobs/{jobId}`.
4. Download `resultUrl.jsonUrl`.
5. Parse `layoutParsingResults[*].markdown.text` into `TextSegment`.

Health should show:

```json
{
  "aistudio_ocr": {
    "token_configured": true,
    "model": "PaddleOCR-VL-1.5"
  }
}
```

Official references:

- PaddleOCR-VL-1.5 model API: `https://ai.baidu.com/ai-doc/AISTUDIO/Vmkz2nz1p`
- AIStudio async OCR API: `https://ai.baidu.com/ai-doc/AISTUDIO/Mml7n69e7`

## Local PaddleOCR

`PaddleOCR` is a local OCR engine, not an API-key service. Use:

```env
OCR_ENGINE=paddle
```

Install PaddleOCR dependencies into the pinned runtime before enabling real video review:

```powershell
E:\NewApplication\CodeToRun\condaEnv\llm-pytorch310\python.exe -m pip install paddlepaddle paddleocr
```

Then confirm readiness:

```powershell
curl.exe "http://127.0.0.1:8000/feishu-skill/health"
```

The response should show:

```json
{
  "dependency_status": {
    "paddle": true,
    "paddleocr": true
  }
}
```

Use local PaddleOCR only when `OCR_ENGINE=paddle`.

## Replacing Mock Feishu API

Replace these functions in `app/services/feishu/feishu_client.py`:

- `get_doc_content(doc_token)`
- `get_bitable_records(app_token, table_id)`
- `write_doc_report(doc_token, report)`
- `write_bitable_result(app_token, table_id, record)`
- `send_message(open_id, content)`

Keep their return shapes stable so `kb_sync.py` and `feishu_skill.py` do not need to change.

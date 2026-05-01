---
name: feishu-video-audit
description: Use this skill when Feishu CLI or an agent needs to operate the video audit system: sync product knowledge from Feishu documents or bitables, trigger a video audit through the FastAPI service, query audit task results, and write structured reports back to Feishu documents or bitables.
---

# Feishu Video Audit

Use this skill as a thin orchestration layer. Do not run OCR, ASR, frame extraction, or LLM checks inside the skill. Trigger the FastAPI service and let `app/services` own audit execution.

## Service Endpoints

Base URL defaults to `http://127.0.0.1:8000`.

- Sync knowledge: `POST /feishu-skill/sync-kb`
- Upload and audit video: `POST /feishu-skill/upload-video`
- Audit existing server-side video ref: `POST /feishu-skill/audit-video`
- Query result: `GET /feishu-skill/result/{task_id}`
- Runtime health: `GET /feishu-skill/health`

Start the service through `scripts/run_api.ps1` so the pinned `llm-pytorch310` Python interpreter is used and runtime environment checks are enabled.

## Commands

### Sync Knowledge Base

Use when the user asks to sync product rules, customer requirements, easy-confusion terms, or error cases from Feishu.

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/sync-kb" \
  -H "Content-Type: application/json" \
  -d '{"doc_token":"mock_doc_token"}'
```

### Check Runtime Health

Use before sync or audit when the user asks to verify local service readiness.

```bash
curl "http://127.0.0.1:8000/feishu-skill/health"
```

### Upload And Audit Video

Use when the user uploads a video through a client or web form. This is the normal user-facing path.

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/upload-video" \
  -F "file=@test-videos/test.mp4" \
  -F "product_id=M5" \
  -F "doc_token=mock_report_doc" \
  -F "bitable_app_token=mock_base_app" \
  -F "table_id=mock_table"
```

### Audit Existing Video Reference

Use only for internal/debug flows where the server already has a valid local path or mock reference.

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

### Query Result

Use the `task_id` returned by the audit response.

```bash
curl "http://127.0.0.1:8000/feishu-skill/result/{task_id}"
```

## Output Contract

Return the service response as-is. The audit result has this shape:

```json
{
  "task_id": "",
  "status": "pass",
  "product_id": "",
  "issues": [],
  "summary": "",
  "feishu_written": true
}
```

`status` can be `pass`, `failed`, or `running`.

## Safety Rules

- Do not call the heavy audit pipeline directly from Feishu CLI.
- Do not ask end users to type local file paths. Use `/upload-video` for uploaded video files.
- Do not edit local knowledge files by hand when syncing from Feishu; call `/sync-kb`.
- Do not start the service with an arbitrary `python`; use `scripts/run_api.ps1`.
- Use `OCR_ENGINE=aistudio_vl` with `AISTUDIO_OCR_TOKEN` when real OCR should call PaddleOCR-VL-1.5 on AIStudio.
- Treat local `PaddleOCR` as a separate local engine. It does not use an API key; use `OCR_ENGINE=paddle` only for local OCR.
- Treat Feishu writes as idempotency-sensitive. Use the returned `task_id` and Feishu record metadata when reporting back.
- Current Feishu client is mock-only. For production, replace `app/services/feishu/feishu_client.py`.

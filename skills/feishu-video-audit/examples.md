# Feishu Video Audit Examples

## Check Runtime Health

User: Check whether the local audit service is running in the correct environment.

Action:

```bash
curl "http://127.0.0.1:8000/feishu-skill/health"
```

## Sync Knowledge

User: Sync the latest M5 customer rules from Feishu.

Action:

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/sync-kb" \
  -H "Content-Type: application/json" \
  -d '{"doc_token":"mock_doc_token"}'
```

## Upload And Audit A Video

User: Review this M5 product video and write the report back to Feishu.

Action:

```bash
curl -X POST "http://127.0.0.1:8000/feishu-skill/upload-video" \
  -F "file=@test-videos/test.mp4" \
  -F "product_id=M5" \
  -F "doc_token=mock_report_doc" \
  -F "bitable_app_token=mock_base_app" \
  -F "table_id=mock_table"
```

## Query Result

User: Check the previous audit result.

Action:

```bash
curl "http://127.0.0.1:8000/feishu-skill/result/{task_id}"
```

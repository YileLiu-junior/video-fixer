from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.config import ALLOWED_EXTENSIONS, BASE_DIR, MAX_FILE_SIZE, UPLOAD_DIR
from app.runtime_check import build_runtime_health
from app.services.feishu.audit_service import run_skill_audit, to_bitable_record
from app.services.feishu.feishu_client import (
    get_doc_content,
    write_bitable_result,
    write_doc_report,
)
from app.services.feishu.kb_sync import sync_knowledge_from_doc


router = APIRouter(prefix="/feishu-skill", tags=["feishu-skill"])

TASK_RESULTS: dict[str, dict[str, Any]] = {}


class SyncKnowledgeRequest(BaseModel):
    doc_token: str = Field(..., min_length=1)


class AuditVideoRequest(BaseModel):
    video_url: str = Field(..., min_length=1)
    product_id: str = Field(..., min_length=1)
    doc_token: str = Field(..., min_length=1)
    bitable_app_token: str = Field(..., min_length=1)
    table_id: str = Field(..., min_length=1)


@router.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "runtime": build_runtime_health(),
    }


@router.post("/sync-kb")
async def sync_kb(request: SyncKnowledgeRequest) -> dict:
    doc_payload = get_doc_content(request.doc_token)
    synced = sync_knowledge_from_doc(doc_payload)
    return {
        "status": "synced",
        "doc_token": request.doc_token,
        "synced": synced,
    }


@router.post("/audit-video")
async def audit_video(request: AuditVideoRequest) -> dict:
    return await _run_audit_and_writeback(
        video_ref=request.video_url,
        product_id=request.product_id,
        doc_token=request.doc_token,
        bitable_app_token=request.bitable_app_token,
        table_id=request.table_id,
    )


@router.post("/upload-video")
async def upload_video(
    product_id: str = Form(...),
    doc_token: str = Form(...),
    bitable_app_token: str = Form(...),
    table_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict:
    save_path = await _save_upload(file)
    try:
        return await _run_audit_and_writeback(
            video_ref=str(save_path),
            product_id=product_id,
            doc_token=doc_token,
            bitable_app_token=bitable_app_token,
            table_id=table_id,
        )
    finally:
        save_path.unlink(missing_ok=True)


async def _run_audit_and_writeback(
    video_ref: str,
    product_id: str,
    doc_token: str,
    bitable_app_token: str,
    table_id: str,
) -> dict:
    knowledge_summary = _load_local_knowledge_summary()
    report = await run_skill_audit(video_ref, product_id)
    report["knowledge"] = knowledge_summary

    doc_result = write_doc_report(doc_token, report)
    bitable_result = write_bitable_result(
        bitable_app_token,
        table_id,
        to_bitable_record(report, video_ref),
    )

    report["feishu_written"] = bool(
        doc_result.get("written") and bitable_result.get("written")
    )
    report["feishu"] = {
        "doc": doc_result,
        "bitable": bitable_result,
    }

    TASK_RESULTS[report["task_id"]] = report
    return report


@router.get("/result/{task_id}")
async def get_result(task_id: str) -> dict:
    result = TASK_RESULTS.get(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="Task result not found")
    return result


def _load_local_knowledge_summary() -> dict:
    knowledge_dir = BASE_DIR / "knowledge"
    return {
        "wiki_products": _count_files(knowledge_dir / "wiki" / "products", "*.md"),
        "rule_files": _count_files(knowledge_dir / "rules", "*.json"),
        "case_files": _count_files(knowledge_dir / "cases", "*.json"),
    }


def _count_files(directory: Path, pattern: str) -> int:
    if not directory.exists():
        return 0
    return len(list(directory.glob(pattern)))


async def _save_upload(file: UploadFile) -> Path:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            400,
            f"Unsupported video extension: {ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    save_path = UPLOAD_DIR / f"{uuid4().hex}{ext}"
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "Uploaded video exceeds max file size.")
    save_path.write_bytes(content)
    return save_path

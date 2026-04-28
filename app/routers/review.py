import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, Request
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader

from app.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from app.services.review import run_review

router = APIRouter()
jinja_env = Environment(
    loader=FileSystemLoader("app/templates"),
    cache_size=0,
)


def _render_template(name: str, request: Request) -> str:
    template = jinja_env.get_template(name)
    return template.render({"request": request})


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main page."""
    return HTMLResponse(_render_template("index.html", request))


@router.post("/review")
async def review_video(file: UploadFile = File(...)):
    """Upload a video and trigger the review pipeline."""
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件格式: {ext}，支持: {', '.join(ALLOWED_EXTENSIONS)}")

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
        save_path.unlink(missing_ok=True)

    return result

import asyncio
import sys

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import UPLOAD_DIR
from app.runtime_check import assert_runtime_env_if_enabled
from app.routers import feishu_skill
from app.routers import review

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

assert_runtime_env_if_enabled()

app = FastAPI(title="视频审核系统", version="0.1.0")

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.include_router(review.router, prefix="/api")
app.include_router(feishu_skill.router)


@app.get("/")
async def root():
    return RedirectResponse(url="/api/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

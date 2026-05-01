import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_BASE = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

OCR_ENGINE = os.getenv("OCR_ENGINE", "paddle")
AISTUDIO_OCR_TOKEN = os.getenv("AISTUDIO_OCR_TOKEN", "")
AISTUDIO_OCR_JOB_URL = os.getenv(
    "AISTUDIO_OCR_JOB_URL",
    "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs",
)
AISTUDIO_OCR_MODEL = os.getenv("AISTUDIO_OCR_MODEL", "PaddleOCR-VL-1.5")
AISTUDIO_OCR_POLL_INTERVAL = float(os.getenv("AISTUDIO_OCR_POLL_INTERVAL", "5"))
AISTUDIO_OCR_TIMEOUT = float(os.getenv("AISTUDIO_OCR_TIMEOUT", "300"))

FEISHU_APP_ID = os.getenv("FEISHU_APP_ID", "")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET", "")
FEISHU_BASE_URL = os.getenv("FEISHU_BASE_URL", "https://open.feishu.cn/open-apis")
FEISHU_SKILL_REAL_AUDIT = os.getenv("FEISHU_SKILL_REAL_AUDIT", "0") == "1"

UPLOAD_DIR = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
FRAME_DIR = BASE_DIR / os.getenv("FRAME_DIR", "frames")

UPLOAD_DIR.mkdir(exist_ok=True)
FRAME_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
MAX_FILE_SIZE = 500 * 1024 * 1024

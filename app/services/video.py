import asyncio
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.config import FRAME_DIR

_executor = ThreadPoolExecutor(max_workers=1)


async def extract_frames(
    video_path: str,
    output_dir: str | None = None,
    fps: float = 1.0,
) -> list[str]:
    """Extract frames from video at given fps using FFmpeg.

    Runs FFmpeg in a thread pool to avoid Windows asyncio subprocess issues.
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
        "-qscale:v", "2",
        "-y",
        output_pattern,
    ]

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(_executor, _run_ffmpeg, cmd)

    frame_files = sorted(out.iterdir(), key=lambda p: int(p.stem.split("_")[1]))
    return [str(f) for f in frame_files]


def _run_ffmpeg(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {result.stderr}")


async def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using FFprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "csv=p=0",
        video_path,
    ]

    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(
        _executor,
        lambda: subprocess.run(cmd, capture_output=True, text=True),
    )
    return float(result.stdout.strip())

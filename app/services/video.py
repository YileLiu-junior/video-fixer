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
        "-qscale:v", "2",
        "-y",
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

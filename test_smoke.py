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

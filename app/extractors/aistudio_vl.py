from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx

from app.config import (
    AISTUDIO_OCR_JOB_URL,
    AISTUDIO_OCR_MODEL,
    AISTUDIO_OCR_POLL_INTERVAL,
    AISTUDIO_OCR_TIMEOUT,
    AISTUDIO_OCR_TOKEN,
)
from app.extractors.base import TextExtractor, TextSegment, TextSource
from app.services.video import extract_frames


class AistudioVLOCRClient:
    def __init__(
        self,
        token: str = AISTUDIO_OCR_TOKEN,
        job_url: str = AISTUDIO_OCR_JOB_URL,
        model: str = AISTUDIO_OCR_MODEL,
        timeout: float = AISTUDIO_OCR_TIMEOUT,
        poll_interval: float = AISTUDIO_OCR_POLL_INTERVAL,
    ) -> None:
        self.token = token
        self.job_url = job_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.poll_interval = poll_interval

    async def recognize_file(self, image_path: str) -> str:
        if not self.token:
            raise RuntimeError("AISTUDIO_OCR_TOKEN is required for OCR_ENGINE=aistudio_vl")

        headers = {"Authorization": f"Bearer {self.token}"}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            job_id = await self._submit_file(client, headers, image_path)
            json_url = await self._wait_for_json_url(client, headers, job_id)
            response = await client.get(json_url)
            response.raise_for_status()
            return response.text

    async def _submit_file(
        self,
        client: httpx.AsyncClient,
        headers: dict[str, str],
        image_path: str,
    ) -> str:
        with open(image_path, "rb") as file_handle:
            response = await client.post(
                self.job_url,
                headers=headers,
                data={"model": self.model},
                files={"file": (Path(image_path).name, file_handle, "application/octet-stream")},
            )
        response.raise_for_status()
        payload = response.json()
        job_id = _get_nested(payload, "data", "jobId") or payload.get("jobId")
        if not job_id:
            raise RuntimeError(f"AIStudio OCR response missing jobId: {payload}")
        return str(job_id)

    async def _wait_for_json_url(
        self,
        client: httpx.AsyncClient,
        headers: dict[str, str],
        job_id: str,
    ) -> str:
        deadline = asyncio.get_running_loop().time() + self.timeout
        while True:
            response = await client.get(f"{self.job_url}/{job_id}", headers=headers)
            response.raise_for_status()
            payload = response.json()

            status = str(
                _get_nested(payload, "data", "status") or payload.get("status") or ""
            ).lower()
            json_url = (
                _get_nested(payload, "data", "resultUrl", "jsonUrl")
                or _get_nested(payload, "resultUrl", "jsonUrl")
                or payload.get("jsonUrl")
            )
            if json_url and status in {"completed", "succeeded", "success", "done"}:
                return str(json_url)
            if status in {"failed", "fail", "error"}:
                raise RuntimeError(f"AIStudio OCR job failed: {payload}")
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError(f"AIStudio OCR job timed out: {job_id}")

            await asyncio.sleep(self.poll_interval)


class AistudioVLOCRExtractor(TextExtractor):
    def __init__(self, client: AistudioVLOCRClient | None = None) -> None:
        self.client = client or AistudioVLOCRClient()

    async def extract(self, video_path: str) -> list[TextSegment]:
        frame_paths = await extract_frames(video_path, fps=1.0)
        segments: list[TextSegment] = []
        for frame_path in frame_paths:
            timestamp = _timestamp_from_frame_path(frame_path)
            jsonl_text = await self.client.recognize_file(frame_path)
            segments.extend(parse_jsonl_segments(jsonl_text, timestamp))
        return _merge_segments(segments)


def parse_jsonl_segments(jsonl_text: str, timestamp_sec: float) -> list[TextSegment]:
    segments: list[TextSegment] = []
    for line in jsonl_text.splitlines():
        line = line.strip()
        if not line:
            continue
        payload = json.loads(line)
        for result in payload.get("layoutParsingResults", []):
            text = _extract_markdown_text(result)
            if not text:
                continue
            segments.append(
                TextSegment(
                    source=TextSource.OCR,
                    text=text,
                    timestamp_sec=timestamp_sec,
                    confidence=1.0,
                    bbox=None,
                )
            )
    return segments


def _extract_markdown_text(result: dict[str, Any]) -> str:
    markdown = result.get("markdown", {})
    if isinstance(markdown, dict):
        return str(markdown.get("text", "")).strip()
    return ""


def _timestamp_from_frame_path(frame_path: str) -> float:
    stem = Path(frame_path).stem
    try:
        frame_index = int(stem.split("_")[1]) - 1
    except (IndexError, ValueError):
        return 0.0
    return float(frame_index)


def _merge_segments(segments: list[TextSegment]) -> list[TextSegment]:
    merged: list[TextSegment] = []
    seen: set[tuple[str, float]] = set()
    for segment in segments:
        key = (segment.text, segment.timestamp_sec)
        if key in seen:
            continue
        seen.add(key)
        merged.append(segment)
    return merged


def _get_nested(payload: dict[str, Any], *keys: str) -> Any:
    current: Any = payload
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current

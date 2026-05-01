from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import Iterable


DEFAULT_REQUIRED_ENV = "llm-pytorch310"
DEFAULT_REQUIRED_PYTHON = (
    r"E:\NewApplication\CodeToRun\condaEnv\llm-pytorch310\python.exe"
)
DEFAULT_DEPENDENCIES = (
    "fastapi",
    "uvicorn",
    "torch",
    "torchvision",
    "transformers",
    "openai",
    "paddle",
    "paddleocr",
)


def build_runtime_health(
    expected_env: str | None = None,
    executable: str | None = None,
    conda_default_env: str | None = None,
    required_python: str | None = None,
    dependencies: Iterable[str] = DEFAULT_DEPENDENCIES,
) -> dict:
    """Build a runtime health payload without importing heavy dependencies."""
    expected_env = expected_env or os.getenv("REQUIRED_CONDA_ENV", DEFAULT_REQUIRED_ENV)
    executable = executable or sys.executable
    conda_default_env = (
        os.getenv("CONDA_DEFAULT_ENV", "")
        if conda_default_env is None
        else conda_default_env
    )
    required_python = required_python or os.getenv(
        "REQUIRED_PYTHON_EXE", DEFAULT_REQUIRED_PYTHON
    )

    normalized_executable = _normalize_path(executable)
    normalized_required_python = _normalize_path(required_python)
    is_expected_env = _matches_env(
        expected_env=expected_env,
        executable=normalized_executable,
        conda_default_env=conda_default_env,
    )
    is_required_python = (
        normalized_executable == normalized_required_python
        if normalized_required_python
        else None
    )

    return {
        "expected_env": expected_env,
        "conda_default_env": conda_default_env,
        "python_executable": executable,
        "required_python": required_python,
        "is_expected_env": is_expected_env,
        "is_required_python": is_required_python,
        "python_version": sys.version.split()[0],
        "dependency_status": {
            name: importlib.util.find_spec(name) is not None for name in dependencies
        },
        "aistudio_ocr": {
            "token_configured": bool(os.getenv("AISTUDIO_OCR_TOKEN", "")),
            "model": os.getenv("AISTUDIO_OCR_MODEL", "PaddleOCR-VL-1.5"),
            "job_url": os.getenv(
                "AISTUDIO_OCR_JOB_URL",
                "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs",
            ),
        },
    }


def assert_runtime_env(
    expected_env: str | None = None,
    executable: str | None = None,
    conda_default_env: str | None = None,
    required_python: str | None = None,
) -> None:
    """Raise early when the service is started from the wrong environment."""
    health = build_runtime_health(
        expected_env=expected_env,
        executable=executable,
        conda_default_env=conda_default_env,
        required_python=required_python,
    )
    if health["is_expected_env"]:
        return

    raise RuntimeError(
        "Wrong Python environment. "
        f"Expected {health['expected_env']!r}, "
        f"got CONDA_DEFAULT_ENV={health['conda_default_env']!r}, "
        f"executable={health['python_executable']!r}."
    )


def assert_runtime_env_if_enabled() -> None:
    if os.getenv("ENFORCE_RUNTIME_ENV", "0") == "1":
        assert_runtime_env()


def _matches_env(
    expected_env: str,
    executable: str,
    conda_default_env: str,
) -> bool:
    if conda_default_env == expected_env:
        return True
    executable_parts = {part.lower() for part in Path(executable).parts}
    return expected_env.lower() in executable_parts


def _normalize_path(value: str) -> str:
    return str(Path(value)).lower()

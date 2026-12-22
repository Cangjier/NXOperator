"""RapidOCR (Python + ONNX Runtime) backend for NXOperator.

The backend is optional.  It is loaded only when OCR is actually requested, so
importing :mod:`nxoperator` does not pull in NumPy/OpenCV/ONNX Runtime.  The
engine returns the same information as the Windows OCR script (text plus a
screen-pixel bounding box), augmented with the recognition confidence.
"""

from __future__ import annotations

import importlib.util
import json
import logging
from pathlib import Path
from typing import Any

_ENGINE: Any | None = None
_LOAD_ERROR: str = ""


class RapidOcrUnavailable(RuntimeError):
    """RapidOCR or its default ONNX Runtime engine is not installed."""


def available() -> bool:
    """Return whether the Python RapidOCR engine can be imported.

    The default RapidOCR engine is ONNX Runtime.  Checking both modules avoids
    selecting RapidOCR only to fail during the first inference.
    """
    if importlib.util.find_spec("rapidocr") is None:
        return False
    if importlib.util.find_spec("onnxruntime") is None:
        return False
    return True


def _engine():
    global _ENGINE, _LOAD_ERROR
    if _ENGINE is not None:
        return _ENGINE
    if not available():
        raise RapidOcrUnavailable(
            "RapidOCR is not installed; install it with "
            "`pip install rapidocr onnxruntime` (or `pip install -e .[rapid]`)."
        )
    try:
        # RapidOCR writes progress info to stderr on first use; warnings keep
        # the operator's own stdout/stderr readable during UI automation.
        logging.getLogger("RapidOCR").setLevel(logging.WARNING)
        from rapidocr import RapidOCR

        _ENGINE = RapidOCR(params={"Global.log_level": "warning"})
        return _ENGINE
    except Exception as exc:  # pragma: no cover - depends on optional install
        _LOAD_ERROR = f"{type(exc).__name__}: {exc}"
        raise RapidOcrUnavailable(f"RapidOCR could not be initialised: {_LOAD_ERROR}") from exc


def recognize(image: str | Path, *, score_threshold: float | None = None) -> list[dict[str, Any]]:
    """Return RapidOCR boxes as dictionaries with image-pixel coordinates.

    Each item has ``text``, ``x``, ``y``, ``width``, ``height`` and ``score``.
    Coordinates are relative to the supplied image; the operator adds the
    screenshot origin afterwards.
    """
    engine = _engine()
    kwargs: dict[str, Any] = {}
    if score_threshold is not None:
        kwargs["text_score"] = float(score_threshold)
    result = engine(str(image), **kwargs)
    if result is None:
        return []
    # RapidOCR 3.x returns a RapidOCROutput whose ``to_json`` method produces a
    # list of dicts (older releases returned a JSON string).
    payload = result.to_json() if hasattr(result, "to_json") else result
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, list):
        return []
    lines: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        text = str(item.get("txt", item.get("text", ""))).strip()
        if text == "":
            continue
        box = item.get("box", item.get("boxes", []))
        try:
            points = [(float(point[0]), float(point[1])) for point in box]
        except (TypeError, ValueError, IndexError):
            continue
        if not points:
            continue
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        try:
            score = float(item.get("score", 0.0))
        except (TypeError, ValueError):
            score = 0.0
        lines.append({
            "text": text,
            "x": int(round(min(xs))),
            "y": int(round(min(ys))),
            "width": int(round(max(xs) - min(xs))),
            "height": int(round(max(ys) - min(ys))),
            "score": score,
        })
    return lines

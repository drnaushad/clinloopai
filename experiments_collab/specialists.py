"""Offline synthetic reader roles. Each gets the same full original report."""

import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PINS = json.loads((ROOT / "installed.json").read_text())
ROLES = {
    "medical": (
        "medgemma:27b",
        "medgemma:4b",
        "medgemma2:26b",
        "medgemma2:e4b",
        "medllama2:latest",
    ),
    "language": ("exaone4.5:33b", "exaone3.5:7.8b"),
    "structure": ("qwen3.8:27b", "qwen3.5:27b", "qwen3.5:4b", "qwen2.5:14b"),
    "reasoning": ("deepseek-r1:32b", "deepseek-r1:70b"),
    "control": ("llama3:latest", "llama3.1:latest"),
}
FOCUS = {
    "medical": "Check each explicit current finding, specimen and recommendation separately.",
    "language": "Check English and Korean scope, negation and laterality. 원문에서 병변과 권고를 각각 확인하세요.",
    "structure": "Check that every selected category and integer span_id is an exact candidate pair. Keep distinct targets separate.",
    "reasoning": "Check temporal order, conditional language, corrections and contradictions. Never infer completion.",
    "control": "",
}
ROLE = {m: k for k, v in ROLES.items() for m in v}


def digest(x):
    return hashlib.sha256(
        json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def binding(doc, name):
    return digest(
        ["synthetic-collab-1", doc, name, PINS[name], ROLE[name], FOCUS[ROLE[name]]]
    )

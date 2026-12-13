"""Conservative UTF-8 and formatting checks for candidate text datasets."""
from __future__ import annotations
from pathlib import Path
from typing import Any

def audit_text_file(path: Path) -> dict[str, Any]:
    path = path.resolve()
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    lines = text.splitlines()
    nonempty = [line for line in lines if line.strip()]
    replacement_count = text.count("\ufffd")
    forbidden_controls = [c for c in text if ord(c) < 32 and c not in "\n\r\t"]
    issues = []
    if not text.strip():
        issues.append("empty_or_whitespace_only")
    if replacement_count:
        issues.append("unicode_replacement_characters")
    if forbidden_controls:
        issues.append("unexpected_control_characters")
    if not nonempty:
        issues.append("no_nonempty_lines")
    duplicate_nonempty_lines = len(nonempty) - len(set(nonempty))
    if duplicate_nonempty_lines:
        issues.append("duplicate_nonempty_lines_require_review")
    return {
        "file": path.name,
        "status": "review_required" if issues else "passed",
        "characters": len(text),
        "utf8_bytes": len(raw),
        "total_lines": len(lines),
        "nonempty_lines": len(nonempty),
        "blank_lines": sum(not line.strip() for line in lines),
        "duplicate_nonempty_lines": duplicate_nonempty_lines,
        "replacement_character_count": replacement_count,
        "unexpected_control_character_count": len(forbidden_controls),
        "issues": issues,
        "limitations": [
            "Does not detect incorrect language labels, grammar errors, factual errors, or paraphrased duplicates.",
            "A pass is only a basic encoding and formatting check, not human language-quality approval."
        ]
    }

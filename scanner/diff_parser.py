#Parse git unified diff output to extract added or changed lines

from __future__ import annotations

import re
from typing import Dict, List


def _normalize_path(path: str) -> str:
    path = path.strip()
    if path.startswith("a/") or path.startswith("b/"):
        return path[2:]
    return path


def parse_unified_diff(diff_text: str) -> List[Dict[str, object]]:
    #Parse a unified git diff and return changed file entries

    files: List[Dict[str, object]] = []
    current: Dict[str, object] = {}
    new_line_number: int = 0

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("diff --git "):
            if current and current.get("changes"):
                files.append(current)
            current = {"file_path": "", "changes": []}
            new_line_number = 0
            continue

        if raw_line.startswith("--- "):
            continue

        if raw_line.startswith("+++ "):
            path = raw_line[4:]
            normalized = _normalize_path(path)
            if normalized != "/dev/null":
                current["file_path"] = normalized
            continue

        if raw_line.startswith("@@ "):
            header = raw_line
            match = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", header)
            if match:
                new_line_number = int(match.group(1))
            else:
                new_line_number = 0
            continue

        if not current:
            continue

        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            current["changes"].append({"line_number": new_line_number, "line": raw_line[1:]})
            new_line_number += 1
            continue

        if raw_line.startswith(" "):
            new_line_number += 1
            continue

        if raw_line.startswith("-"):
            continue

    if current and current.get("changes"):
        files.append(current)

    return files

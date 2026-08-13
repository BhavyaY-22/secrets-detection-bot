#Orchestrate secret scanning for git unified diffs

from __future__ import annotations

from typing import Dict, List, Optional

from .diff_parser import parse_unified_diff
from .entropy import find_entropy_secrets
from .patterns import find_secrets


def scan_unified_diff(
    diff_text: str,
    patterns_path: Optional[str] = None,
    min_entropy: float = 4.5,
    min_length: int = 16,
    entropy_candidate_pattern: Optional[str] = None,
) -> List[Dict[str, object]]:
    #Scan only added or changed lines from a git unified diff
    file_results: List[Dict[str, object]] = []
    for file_entry in parse_unified_diff(diff_text):
        file_path = file_entry.get("file_path", "")
        pattern_matches: List[Dict[str, object]] = []
        entropy_matches: List[Dict[str, object]] = []

        for change in file_entry.get("changes", []):
            line = change.get("line", "")
            diff_line_number = change.get("line_number")

            matches = find_secrets(line, patterns_path)
            for match in matches:
                match["diff_line_number"] = diff_line_number
                pattern_matches.append(match)

            entropy_candidates = find_entropy_secrets(
                line,
                min_entropy=min_entropy,
                min_length=min_length,
                candidate_pattern=entropy_candidate_pattern,
            )
            for secret in entropy_candidates:
                secret["diff_line_number"] = diff_line_number
                entropy_matches.append(secret)

        if pattern_matches or entropy_matches:
            file_results.append(
                {
                    "file_path": file_path,
                    "pattern_matches": pattern_matches,
                    "entropy_matches": entropy_matches,
                }
            )
    return file_results

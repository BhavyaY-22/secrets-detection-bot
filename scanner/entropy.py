#Entropy based secret detection

from __future__ import annotations

import math
import re
from bisect import bisect_right
from typing import Dict, List, Optional


def shannon_entropy(value: str) -> float:
    #Compute Shannon entropy for a string
    if not value:
        return 0.0
    counts = {}
    for char in value:
        counts[char] = counts.get(char, 0) + 1
    length = len(value)
    entropy = 0.0
    for count in counts.values():
        probability = count / length
        entropy -= probability * math.log2(probability)
    return entropy


def is_high_entropy_secret(value: str, min_entropy: float = 4.5, min_length: int = 16) -> bool:
    #Return True when value looks like a high-entropy secret/password.
    if len(value) < min_length:
        return False
    return shannon_entropy(value) >= min_entropy


def _line_number_for_position(text: str, position: int) -> int:
    line_starts = [0] + [m.end() for m in re.finditer(r"\n", text)]
    return bisect_right(line_starts, position)


def find_entropy_secrets(
    text: str,
    min_entropy: float = 4.5,
    min_length: int = 16,
    candidate_pattern: Optional[str] = None,
) -> List[Dict]:
    #Find high-entropy candidate secrets in text.
    if candidate_pattern is None:
        candidate_pattern = r"[A-Za-z0-9/+=_.-]{8,}"
    regex = re.compile(candidate_pattern)
    results: List[Dict] = []
    for match in regex.finditer(text):
        token = match.group(0)
        if is_high_entropy_secret(token, min_entropy=min_entropy, min_length=min_length):
            results.append(
                {
                    "match": token,
                    "entropy": round(shannon_entropy(token), 3),
                    "span": match.span(),
                    "line": _line_number_for_position(text, match.start()),
                }
            )
    return results


__all__ = ["shannon_entropy", "is_high_entropy_secret", "find_entropy_secrets"]

#Pattern-based secret detection module that loads regex patterns from an external JSON file to search text or files for potential secrets.

from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Pattern


DEFAULT_PATTERNS_FILE = os.path.join(os.path.dirname(__file__), "patterns.json")


def load_patterns(path: Optional[str] = None) -> List[Dict]:
	#Load patterns from a JSON file

	if path is None:
		path = DEFAULT_PATTERNS_FILE
	with open(path, "r", encoding="utf-8") as fh:
		data = json.load(fh)
	return data


def compile_patterns(patterns: List[Dict]) -> List[Dict[str, object]]:
	#Compile regex strings from pattern dicts

	compiled = []
	for p in patterns:
		name = p.get("name", "unnamed")
		regex = p.get("regex")
		desc = p.get("description", "")
		if not regex:
			continue
		try:
			cre = re.compile(regex)
		except re.error:
			# try compiling with DOTALL as a fallback
			cre = re.compile(regex, re.DOTALL)
		compiled.append({"name": name, "regex": cre, "description": desc})
	return compiled


def find_secrets(text: str, patterns_path: Optional[str] = None) -> List[Dict]:
	#Search text for matches against patterns loaded from patterns_path

	patterns = load_patterns(patterns_path)
	compiled = compile_patterns(patterns)
	results: List[Dict] = []
	# Precompute line starts for line number calculation
	line_starts = [0]
	for m in re.finditer("\n", text):
		line_starts.append(m.end())

	def line_for_pos(pos: int) -> int:
		ln = 1
		for i, start in enumerate(line_starts):
			if start > pos:
				break
			ln = i + 1
		return ln

	for p in compiled:
		name = p["name"]
		cre: Pattern = p["regex"] 
		desc = p.get("description", "")
		for m in cre.finditer(text):
			match_text = m.group(0)
			start, end = m.span()
			results.append({
				"name": name,
				"description": desc,
				"match": match_text,
				"span": (start, end),
				"line": line_for_pos(start),
			})
	return results


def find_secrets_in_file(path: str, patterns_path: Optional[str] = None) -> List[Dict]:
	#Open a file and run find_secrets on its contents.
	with open(path, "r", encoding="utf-8", errors="ignore") as fh:
		text = fh.read()
	return find_secrets(text, patterns_path)


__all__ = ["load_patterns", "compile_patterns", "find_secrets", "find_secrets_in_file"]

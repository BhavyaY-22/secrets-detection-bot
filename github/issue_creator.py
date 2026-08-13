# Auto-remediation helper

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import uuid
from typing import Dict, List, Optional

try:
	import requests
except Exception:  # pragma: no cover - requests expected in CI
	requests = None


PLACEHOLDER = "REDACTED_BY_AUTOREMEDIATE"


def safe_run(cmd: List[str], cwd: Optional[str] = None) -> None:
	print("$", " ".join(cmd))
	subprocess.check_call(cmd, cwd=cwd)


def redact_files_from_results(results: List[Dict], repo_root: str = ".") -> List[str]:
	"""Apply simple redaction replacements to files and return list of changed files.

	The function replaces exact `match` occurrences found in `results`.
	"""
	changed_files: List[str] = []
	# group matches by file
	files_map: Dict[str, List[str]] = {}
	for entry in results:
		path = entry.get("file_path")
		if not path:
			continue
		for m in entry.get("pattern_matches", []) + entry.get("entropy_matches", []):
			match_text = m.get("match") or m.get("line")
			if match_text:
				files_map.setdefault(path, []).append(match_text)

	for path, matches in files_map.items():
		full = os.path.join(repo_root, path)
		if not os.path.exists(full):
			print(f"Skipping missing file: {full}")
			continue
		with open(full, "r", encoding="utf-8", errors="ignore") as fh:
			content = fh.read()

		original = content
		for i, token in enumerate(sorted(set(matches), key=len, reverse=True)):
			# avoid accidental partial replacements by replacing exact literal
			if token in content:
				placeholder = f"{PLACEHOLDER}_{i}_{uuid.uuid4().hex[:8]}"
				content = content.replace(token, placeholder)

		if content != original:
			with open(full, "w", encoding="utf-8") as fh:
				fh.write(content)
			changed_files.append(path)

	return changed_files


def git_create_branch_and_push(branch: str, token: str, repo: str) -> None:
	# configure remote with token for push
	remote_url = f"https://x-access-token:{token}@github.com/{repo}.git"
	safe_run(["git", "checkout", "-b", branch])
	safe_run(["git", "add", "-A"])
	safe_run(["git", "commit", "-m", "Redact detected secrets (auto-remediation)"],)
	safe_run(["git", "remote", "set-url", "origin", remote_url])
	safe_run(["git", "push", "-u", "origin", branch])


def create_pull_request(repo: str, head: str, base: str, title: str, body: str, token: str) -> Dict:
	if requests is None:
		raise RuntimeError("requests is required to create PRs")
	url = f"https://api.github.com/repos/{repo}/pulls"
	headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
	payload = {"title": title, "head": head, "base": base, "body": body}
	resp = requests.post(url, headers=headers, json=payload)
	resp.raise_for_status()
	return resp.json()


def main(argv: Optional[List[str]] = None) -> int:
	import argparse

	parser = argparse.ArgumentParser(description="Auto-remediation: open a PR that redacts detected secrets")
	parser.add_argument("--results", required=True, help="Path to JSON results produced by the scanner")
	parser.add_argument("--repo", help="owner/repo (falls back to GITHUB_REPOSITORY env)")
	parser.add_argument("--base", default=os.environ.get("GITHUB_BASE_REF", "main"), help="Base branch for PR")
	parser.add_argument("--branch", help="Branch name to create (auto-generated if omitted)")
	args = parser.parse_args(argv)

	token = os.environ.get("GITHUB_TOKEN")
	repo = args.repo or os.environ.get("GITHUB_REPOSITORY")

	if not token or not repo:
		print("GITHUB_TOKEN and GITHUB_REPOSITORY are required in the environment", file=sys.stderr)
		return 2

	with open(args.results, "r", encoding="utf-8") as fh:
		results = json.load(fh)

	if not results:
		print("No findings to remediate.")
		return 0

	branch = args.branch or f"auto/remediate/{uuid.uuid4().hex[:8]}"

	changed = redact_files_from_results(results)
	if not changed:
		print("No files changed by redaction; aborting remediation.")
		return 0

	# create branch, commit and push
	git_create_branch_and_push(branch, token, repo)

	title = "Auto-remediation: redact detected secret(s)"
	body = (
		"This PR was opened automatically to redact secrets detected by the scanner.\n\n"
		"Please review the changes carefully before merging. If the redaction removed a sensitive string in error, revert or adjust the changes and re-run the scanner."
	)

	pr = create_pull_request(repo, head=branch, base=args.base, title=title, body=body, token=token)
	print("Opened PR:", pr.get("html_url"))
	return 0


if __name__ == "__main__":
	raise SystemExit(main())


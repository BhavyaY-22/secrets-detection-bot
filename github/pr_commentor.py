#Post scanner findings as a PR comment using the GitHub REST API.

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List

try:
	import requests
except Exception:  # pragma: no cover - requests should be installed in CI
	requests = None


def build_comment(results: List[Dict[str, Any]]) -> str:
	if not results:
		return "No secrets found by the scanner."

	lines: List[str] = [
		"## Secrets Detection Report",
		"The automated scanner detected potential secrets in the changed lines of this PR.",
		"\n---\n",
	]

	for file_entry in results:
		file_path = file_entry.get("file_path", "(unknown)")
		lines.append(f"### {file_path}")

		pattern_matches = file_entry.get("pattern_matches", [])
		entropy_matches = file_entry.get("entropy_matches", [])

		if pattern_matches:
			lines.append("- Pattern matches:")
			for m in pattern_matches:
				name = m.get("name", "pattern")
				match_text = m.get("match") or m.get("line") or ""
				ln = m.get("line", m.get("diff_line_number", ""))
				lines.append(f"  - **{name}** — `{match_text}` (line: {ln})")

		if entropy_matches:
			lines.append("- Entropy matches:")
			for m in entropy_matches:
				match_text = m.get("match", "")
				entropy = m.get("entropy")
				ln = m.get("line", m.get("diff_line_number", ""))
				lines.append(f"  - `{match_text}` — entropy={entropy} (line: {ln})")

		lines.append("")

	lines.append("---")
	lines.append(
		"If these findings are false positives, please rotate the exposed secret and mark this comment as resolved."
	)
	return "\n".join(lines)


def post_comment(repo: str, pr_number: int, body: str, token: str) -> Dict[str, Any]:
	if requests is None:
		raise RuntimeError("requests library is required to post PR comments")

	owner_repo = repo
	url = f"https://api.github.com/repos/{owner_repo}/issues/{pr_number}/comments"
	headers = {
		"Authorization": f"Bearer {token}",
		"Accept": "application/vnd.github+json",
	}
	resp = requests.post(url, headers=headers, json={"body": body})
	resp.raise_for_status()
	return resp.json()


def main(argv: List[str] | None = None) -> int:
	parser = argparse.ArgumentParser(description="Post scanner results as PR comment")
	parser.add_argument("--results", "--results-file", dest="results", help="JSON results file (path)")
	parser.add_argument("--repo", help="Repository in owner/repo format. Falls back to GITHUB_REPOSITORY env")
	parser.add_argument("--pr", type=int, help="Pull request number. Falls back to GITHUB_PR_NUMBER env")
	args = parser.parse_args(argv)

	results_path = args.results
	if not results_path:
		print("No results file provided; reading JSON from stdin...", file=sys.stderr)
		data = json.load(sys.stdin)
	else:
		with open(results_path, "r", encoding="utf-8") as fh:
			data = json.load(fh)

	repo = args.repo or os.environ.get("GITHUB_REPOSITORY")
	pr = args.pr or (os.environ.get("GITHUB_PR_NUMBER") and int(os.environ.get("GITHUB_PR_NUMBER")))
	token = os.environ.get("GITHUB_TOKEN")

	if not repo:
		print("ERROR: repository not specified via --repo or GITHUB_REPOSITORY", file=sys.stderr)
		return 2
	if not pr:
		print("ERROR: PR number not specified via --pr or GITHUB_PR_NUMBER", file=sys.stderr)
		return 2
	if not token:
		print("ERROR: GITHUB_TOKEN not found in environment", file=sys.stderr)
		return 2

	body = build_comment(data)
	posted = post_comment(repo, pr, body, token)
	print("Posted comment:", posted.get("html_url"))
	return 0


if __name__ == "__main__":
	raise SystemExit(main())

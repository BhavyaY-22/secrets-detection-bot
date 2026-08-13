# secrets-detection-bot

A lightweight CI/CD security tool that scans pull requests for hardcoded secrets — combining regex pattern matching with Shannon entropy analysis — and blocks merges when high-confidence findings are detected.

Built to mirror a real-world product/application security workflow: detect on PR, report inline, and give a required status check that gates the merge.

## Why this exists

Regex alone only catches secrets with a known, structured format (AWS keys, GitHub tokens, PEM headers). It misses custom or vendor-specific secrets that have no recognizable prefix. Entropy analysis fills that gap by flagging strings that are _statistically_ random-looking, regardless of format — at the cost of more false positives, which this project mitigates with allowlisting and path exclusions.

Diff-only scanning keeps the check fast and narrowly scoped to what a PR actually introduces, rather than re-flagging pre-existing issues in the repo on every push.

This isn't a replacement for mature tools like Gitleaks or TruffleHog — it's a from-scratch implementation built to demonstrate the underlying detection logic and CI integration end to end.

## Features

- **Pattern-based detection** — regex rules stored in [`scanner/patterns.json`](scanner/patterns.json), loaded and matched via [`scanner/patterns.py`](scanner/patterns.py).
- **Entropy-based detection** — Shannon entropy scoring in [`scanner/entropy.py`](scanner/entropy.py), with configurable threshold and minimum string length.
- **Diff-only scanning** — parses unified `git diff` output and scans only added/changed lines ([`scanner/diff_parser.py`](scanner/diff_parser.py), [`scanner/scanner.py`](scanner/scanner.py)).
- **GitHub Actions integration** — runs on PR open/update and scans only the changed lines: [`.github/workflows/scan.yml`](.github/workflows/scan.yml).
- **PR comment reporting** — posts findings directly on the pull request via [`github/pr_commentor.py`](github/pr_commentor.py).
- **Optional auto-remediation** — opens a remediation branch/PR with detected strings redacted for human review, via [`github/issue_creator.py`](github/issue_creator.py). The workflow always fails on detection so a human must review and approve before merge.
- **Test coverage** — [`tests/test_patterns.py`](tests/test_patterns.py) and [`tests/test_entropy.py`](tests/test_entropy.py) validate detection against known secrets and known false positives (UUIDs, hashes, etc).

## Setup

1. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

2. Activate it:

   ```bash
   # macOS / Linux
   source .venv/bin/activate

   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Running locally

Run the test suite:

```bash
python -m pytest -q
```

Run the quick integration test (creates a sample file, scans a fake diff, previews the PR comment, and performs a local redaction):

```bash
python scripts/integration_test.py
```

Scan a unified diff file directly and print JSON results:

```bash
python -c "
from pathlib import Path
from scanner import scan_unified_diff
print(scan_unified_diff(Path('pr.diff').read_text()))
"
```

## CI behavior

On pull request open/update, [`.github/workflows/scan.yml`](.github/workflows/scan.yml):

1. Generates a unified diff for the PR and writes it to `pr.diff`.
2. Runs the diff-only scanner and writes results to `pr_results.json`.
3. Posts findings as a PR comment via `github/pr_commentor.py` (requires a `GITHUB_TOKEN` with `pull-requests: write` permission).
4. Optionally runs `github/issue_creator.py` to open a remediation branch/PR. The workflow job fails on any finding, so the check blocks merge until a human reviews and resolves it.

## Configuration

| Setting               | Location                                         | Default           |
| --------------------- | ------------------------------------------------ | ----------------- |
| Regex rules           | [`scanner/patterns.json`](scanner/patterns.json) | —                 |
| Entropy threshold     | `scanner/entropy.py` → `find_entropy_secrets`    | `min_entropy=4.5` |
| Minimum string length | `scanner/entropy.py` → `find_entropy_secrets`    | `min_length=16`   |

## Known limitations

- Entropy scoring cannot distinguish plaintext secrets from intentionally encrypted/ciphertext blobs (e.g. SOPS, Ansible Vault) — both look statistically random. Excluding known encrypted file patterns is recommended.
- Auto-remediation performs literal string replacement, not language-aware editing — review generated PRs carefully before merging.
- Diff-only scanning means secrets already present in the repo before this tool was added will not be caught by the PR check; a separate scheduled full-repo scan is recommended for that.

## Project structure

```
secrets-detection-bot/
├── .github/workflows/scan.yml   # CI workflow
├── scanner/
│   ├── patterns.json            # regex rules
│   ├── patterns.py              # pattern loader/matcher
│   ├── entropy.py               # Shannon entropy scoring
│   ├── diff_parser.py           # unified diff parser
│   └── scanner.py               # scan orchestration
├── github/
│   ├── pr_commentor.py          # PR comment formatting/posting
│   └── issue_creator.py         # auto-remediation branch/PR creator
├── tests/
│   ├── test_patterns.py
│   └── test_entropy.py
├── scripts/
│   └── integration_test.py
└── requirements.txt
```

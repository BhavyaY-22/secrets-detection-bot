import json, os
from pathlib import Path
from scanner import scan_unified_diff
import github.pr_commentor as pr_commentor
import github.issue_creator as issue_creator

# Prepare sample file
workdir = Path.cwd()
sample_dir = workdir / 'scanner_test_dir'
sample_dir.mkdir(exist_ok=True)
file_path = sample_dir / 'sample.txt'
secret = "API_KEY = 'abcd1234efgh5678ijkl'"
file_content = "Line one\n" + secret + "\nLine three\n"
file_path.write_text(file_content)
print('Wrote sample file:', file_path)

# Craft a unified diff that adds the secret line
diff_text = f"""diff --git a/{file_path} b/{file_path}
index 0000000..1111111 100644
--- a/{file_path}
+++ b/{file_path}
@@ -1,2 +1,3 @@
 Line one
+{secret}
 Line three
"""

# Run scan
results = scan_unified_diff(diff_text)
print('Scan results JSON:', json.dumps(results, indent=2))

# Build PR comment
comment = pr_commentor.build_comment(results)
print('\n--- PR Comment Preview ---\n')
print(comment)

# Save results
Path('pr_results.json').write_text(json.dumps(results))

# Apply local redaction (no git operations)
changed_files = issue_creator.redact_files_from_results(results, repo_root='.')
print('\nChanged files during redaction:', changed_files)
if changed_files:
    print('\nRedacted file excerpt:')
    print(Path(changed_files[0]).read_text()[:400])
else:
    print('No files redacted')

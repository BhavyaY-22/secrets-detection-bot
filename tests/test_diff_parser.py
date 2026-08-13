from scanner import diff_parser, scanner


DIFF_SAMPLE = """diff --git a/example.txt b/example.txt
index 83db48f..b7d13a6 100644
--- a/example.txt
+++ b/example.txt
@@ -1,3 +1,4 @@
 Line one
+Added API_KEY = 'abcd1234efgh5678ijkl'
 Line two
-Line three
+Line three updated
"""


def test_parse_unified_diff_returns_added_lines():
    files = diff_parser.parse_unified_diff(DIFF_SAMPLE)
    assert len(files) == 1
    assert files[0]["file_path"] == "example.txt"
    assert files[0]["changes"][0]["line"] == "Added API_KEY = 'abcd1234efgh5678ijkl'"
    assert files[0]["changes"][1]["line"] == "Line three updated"


def test_scan_unified_diff_matches_changed_lines():
    results = scanner.scan_unified_diff(DIFF_SAMPLE)
    assert len(results) == 1
    file_result = results[0]
    assert file_result["file_path"] == "example.txt"
    assert any(match["name"] == "Generic API Key Style" for match in file_result["pattern_matches"])
    assert any(match["line"] == "Added API_KEY = 'abcd1234efgh5678ijkl'" for match in file_result["pattern_matches"])

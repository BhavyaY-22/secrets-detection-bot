import os

from scanner import patterns


def test_find_aws_access_key():
	sample = "aws_access_key_id = AKIA1234567890ABCD12"
	res = patterns.find_secrets(sample)
	assert any(r["name"] == "AWS Access Key ID" for r in res)


def test_find_generic_api_key_assignment():
	sample = "API_KEY = 'abcd1234efgh5678ijkl'"
	res = patterns.find_secrets(sample)
	assert any(r["name"] == "Generic API Key Style" for r in res)


def test_find_bearer_token():
	sample = "Authorization: Bearer mF_9.B5f-4.1JqM_H1j2K3l4MnOpQrStUv"
	res = patterns.find_secrets(sample)
	assert any(r["name"] == "Bearer Token" for r in res)


def test_load_default_patterns_file_exists():
	assert os.path.exists(os.path.join(os.path.dirname(patterns.__file__), "patterns.json"))


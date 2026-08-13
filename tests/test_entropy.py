from scanner import entropy


def test_shannon_entropy_basic():
    assert entropy.shannon_entropy("") == 0.0
    assert entropy.shannon_entropy("aaaa") == 0.0
    assert entropy.shannon_entropy("abcd") == 2.0


def test_is_high_entropy_secret():
    assert entropy.is_high_entropy_secret("Q2hhdEdQMTIzNDU2Nzg5MGFiY2Q=", min_entropy=3.5, min_length=16)
    assert not entropy.is_high_entropy_secret("password1234", min_entropy=3.5, min_length=16)


def test_find_entropy_secrets():
    sample = "token = Q2hhdEdQMTIzNDU2Nzg5MGFiY2Q=\npassword = lowentropy"
    results = entropy.find_entropy_secrets(sample, min_entropy=3.5, min_length=16)
    assert any(r["match"] == "Q2hhdEdQMTIzNDU2Nzg5MGFiY2Q=" for r in results)
    assert all(r["entropy"] >= 3.5 for r in results)

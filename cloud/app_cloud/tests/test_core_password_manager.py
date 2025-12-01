from cloud.app_cloud.core.password_manager import hash_password, verify_password


def test_hash_password_returns_bcrypt_hash_and_is_random():
    p = "S3cure!"
    h1 = hash_password(p)
    h2 = hash_password(p)
    assert isinstance(h1, str) and isinstance(h2, str)
    assert h1.startswith("$2") and h2.startswith("$2")
    assert h1 != h2


def test_verify_password_true_for_correct_password():
    p = "S3cure!"
    h = hash_password(p)
    assert verify_password(p, h) is True


def test_verify_password_false_for_wrong_password():
    p = "S3cure!"
    h = hash_password(p)
    assert verify_password("wrong", h) is False


def test_verify_password_false_for_malformed_hash():
    assert verify_password("anything", "not-a-bcrypt-hash") is False




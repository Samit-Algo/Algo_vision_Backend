from cloud.app_cloud.core.configuration import get_settings


def test_settings_reads_environment(monkeypatch):
    monkeypatch.setenv("MONGO_URI", "mongodb://example:27018")
    monkeypatch.setenv("MONGO_DB_NAME", "unit_db")
    monkeypatch.setenv("JWT_SECRET_KEY", "secret123")
    monkeypatch.setenv("JWT_ALGORITHM", "HS512")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120")

    settings = get_settings()
    assert settings.mongo_uri == "mongodb://example:27018"
    assert settings.mongo_database_name == "unit_db"
    assert settings.jwt_secret_key == "secret123"
    assert settings.jwt_algorithm == "HS512"
    assert settings.access_token_expire_minutes == 120




from pathlib import Path

from emergence_engineering.settings import Settings


def test_settings_default_model(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_BASEURL", raising=False)

    settings = Settings(_env_file=None)

    assert settings.openai_api_key is None
    assert settings.openai_model == "gpt-5.6"
    assert settings.openai_baseurl is None


def test_settings_reads_environment(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_BASEURL", "https://gateway.example.test/v1")

    settings = Settings(_env_file=None)

    assert settings.require_openai_api_key() == "test-secret"
    assert settings.openai_model == "test-model"
    assert str(settings.openai_baseurl) == "https://gateway.example.test/v1"


def test_settings_reads_exact_baseurl_from_dotenv(
    tmp_path: Path,
    monkeypatch,
) -> None:
    for variable in ("OPENAI_API_KEY", "OPENAI_MODEL", "OPENAI_BASEURL"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "OPENAI_API_KEY=dotenv-secret\n"
        "OPENAI_MODEL=dotenv-model\n"
        "OPENAI_BASEURL=http://localhost:8080/v1\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.require_openai_api_key() == "dotenv-secret"
    assert settings.openai_model == "dotenv-model"
    assert str(settings.openai_baseurl) == "http://localhost:8080/v1"


def test_blank_baseurl_is_unset(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_BASEURL", "   ")

    settings = Settings(_env_file=None)

    assert settings.openai_baseurl is None

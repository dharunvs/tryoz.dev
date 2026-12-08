from app import config


def test_settings_load_dotenv_without_overriding_exported_values(
    monkeypatch, tmp_path
) -> None:  # type: ignore[no-untyped-def]
    dotenv_path = tmp_path / ".env"
    dotenv_path.write_text(
        "DATABASE_URL=postgresql+psycopg://dotenv:test@localhost:5432/dotenv\n"
        "OPENAI_API_KEY=dotenv-key\n"
        "OPENAI_BASE_URL=https://dotenv.example/v1\n"
        "EMBEDDING_MODEL=dotenv-model\n"
        "EMBEDDING_DIMENSIONS=768\n"
    )
    monkeypatch.setattr(config, "DOTENV_PATH", dotenv_path)
    for name in (
        "DATABASE_URL",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "EMBEDDING_MODEL",
        "EMBEDDING_DIMENSIONS",
    ):
        monkeypatch.delenv(name, raising=False)

    settings = config.get_settings()

    assert settings.database_url.endswith("/dotenv")
    assert settings.openai_api_key == "dotenv-key"
    assert settings.openai_base_url == "https://dotenv.example/v1"
    assert settings.embedding_model == "dotenv-model"
    assert settings.embedding_dimensions == 768

    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "1024")
    assert config.get_settings().embedding_dimensions == 1024


def test_settings_reject_invalid_embedding_dimensions(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "zero")

    try:
        config.get_settings()
    except config.SettingsError as error:
        assert str(error) == "EMBEDDING_DIMENSIONS must be an integer."
    else:
        raise AssertionError("Invalid embedding dimensions should be rejected")

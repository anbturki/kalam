import pytest

from kalam.config import ConfigError, database_url


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_plain_schemes_are_switched_to_psycopg(monkeypatch, scheme):
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://u:p@host/db?sslmode=require")
    assert database_url() == "postgresql+psycopg://u:p@host/db?sslmode=require"


def test_explicit_driver_url_is_left_alone(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@host/db")
    assert database_url() == "postgresql+psycopg://u:p@host/db"


def test_missing_url_names_the_variable(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr("kalam.config.load_dotenv", lambda *args, **kwargs: None)
    with pytest.raises(ConfigError, match="DATABASE_URL"):
        database_url()

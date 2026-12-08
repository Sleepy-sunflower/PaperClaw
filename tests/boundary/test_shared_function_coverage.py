"""Scenario: A reviewer verifies coverage and boundary behavior."""

import pytest

from app.config import load_embedding_settings, load_settings


@pytest.mark.parametrize("value", [None, "  "])
def test_missing_database_configuration_exits_before_startup(monkeypatch, capsys, value):
    if value is None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATABASE_URL", value)
    with pytest.raises(SystemExit) as failure:
        load_settings()
    assert failure.value.code == 1
    assert capsys.readouterr().err.strip() == "missing required setting: DATABASE_URL"


@pytest.mark.parametrize("dimension", ["2047", "2048", "2049", "invalid", ""])
def test_embedding_dimension_must_be_an_integer_equal_to_2048(monkeypatch, dimension):
    for name in ("BASE_URL", "API_KEY", "MODEL"):
        monkeypatch.setenv("EMBEDDING_" + name, "synthetic")
    monkeypatch.setenv("EMBEDDING_DIM", dimension)
    result = load_embedding_settings()
    if dimension == "2048":
        assert result == ("synthetic",) * 3
    else:
        assert result is None

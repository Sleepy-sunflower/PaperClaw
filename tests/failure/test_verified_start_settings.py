"""Incomplete configuration is recoverable without revealing any values."""
import pytest

from tools import verified_start as start


@pytest.mark.parametrize("fault", ["missing", "mismatch", "missing-file"])
def test_unusable_database_keeps_state(monkeypatch, tmp_path, fault):
    path = tmp_path / ".env"
    private = "synthetic-secret-for-validation"
    if fault != "missing-file":
        path.write_text(private)
    cfg = {"name": "isolated", "volumes": {"pgdata": {"name": "kept"}},
           "services": {"db": {"environment": {"POSTGRES_USER": "u", "POSTGRES_DB": "p",
                                               "POSTGRES_PASSWORD": "" if fault == "missing" else private}},
                        "api": {"environment": {"DATABASE_URL": "postgresql://u:other@db/p"}}}}
    monkeypatch.setattr(start, "ROOT", tmp_path)
    monkeypatch.setattr(start, "configuration", lambda *args: cfg)
    monkeypatch.setattr(start, "output", lambda cmd, env: "kept" if "volume" in cmd else "")
    expected = "恢复原 .env" if fault == "missing-file" else "POSTGRES_PASSWORD"
    with pytest.raises(RuntimeError, match=expected) as caught:
        start.local_settings({})
    assert private not in str(caught.value) and "postgresql://" not in str(caught.value)
    if fault != "missing-file":
        assert path.read_text() == private
    else:
        assert not path.exists()


def test_complete_model_configuration_reports_presence_only(monkeypatch, tmp_path, capsys):
    (tmp_path / ".env").touch()
    db = {"POSTGRES_USER": "u", "POSTGRES_PASSWORD": "example", "POSTGRES_DB": "p"}
    api = {f"{group}_{key}": "test-setting-value"
           for group in ("LLM", "EMBEDDING") for key in ("BASE_URL", "API_KEY", "MODEL")}
    api.update(DATABASE_URL="postgresql://u:example@db/p", EMBEDDING_DIM="2048")
    cfg = {"name": "isolated", "volumes": {"pgdata": {"name": "kept"}},
           "services": {"db": {"environment": db},
                        "api": {"environment": api, "ports": [{"published": "8000"}]}}}
    monkeypatch.setattr(start, "ROOT", tmp_path)
    monkeypatch.setattr(start, "configuration", lambda *args: cfg)
    monkeypatch.setattr(start, "output", lambda cmd, env: "")
    assert start.local_settings({}) == 8000
    message = capsys.readouterr().out
    assert message.count("齐全（尚未实测真实服务）") == 2
    assert "test-setting-value" not in message and "example" not in message

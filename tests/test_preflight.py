from kalam.adapters import preflight


def test_old_deno_fails(monkeypatch):
    monkeypatch.setattr(preflight.shutil, "which", lambda name: "/bin/deno")
    monkeypatch.setattr(preflight, "tool_version", lambda binary, flag: (2, 1, 0))
    check = preflight.check_deno()
    assert not check.ok
    assert "older than 2.3.0" in check.detail


def test_recent_deno_passes(monkeypatch):
    monkeypatch.setattr(preflight.shutil, "which", lambda name: "/bin/deno")
    monkeypatch.setattr(preflight, "tool_version", lambda binary, flag: (2, 9, 7))
    assert preflight.check_deno().ok


def test_missing_tool_blocks_ingest(monkeypatch):
    monkeypatch.setattr(preflight.shutil, "which", lambda name: None)
    try:
        preflight.require_ingest_tools()
    except preflight.PreflightError as error:
        assert "yt-dlp" in str(error)
    else:
        raise AssertionError("expected PreflightError")

import subprocess

import pytest

from kalam.adapters import ytdlp


def test_empty_result_raises_with_the_yt_dlp_reason(tmp_path, monkeypatch):
    stderr = "WARNING: x\nERROR: [youtube] abc: Sign in to confirm you're not a bot\n"
    monkeypatch.setattr(ytdlp, "run", lambda args: subprocess.CompletedProcess(args, 1, "", stderr))

    with pytest.raises(ytdlp.YtDlpError, match="not a bot"):
        ytdlp.YtDlpMedia(tmp_path).videos("https://youtu.be/abc")


def test_last_error_prefers_error_lines():
    assert ytdlp.last_error("WARNING: a\nERROR: b\nWARNING: c") == "ERROR: b"
    assert ytdlp.last_error("") == "yt-dlp returned nothing"


def test_parse_percent_reads_the_progress_template_line():
    assert ytdlp.parse_percent("kalam-progress 1024 4096 NA\n") == 25
    assert ytdlp.parse_percent("kalam-progress 2048 NA 4096.0\n") == 50
    assert ytdlp.parse_percent("kalam-progress 1024 NA NA\n") is None
    assert ytdlp.parse_percent("[download] Destination: a.webm\n") is None

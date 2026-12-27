import pytest
from sqlalchemy.exc import OperationalError

from kalam.adapters.postgres import connection
from kalam.adapters.postgres.connection import retry_dropped


def dropped() -> OperationalError:
    return OperationalError("UPDATE jobs", {}, Exception("SSL error: unexpected eof while reading"))


def test_a_dropped_connection_is_retried_until_it_works(monkeypatch):
    monkeypatch.setattr(connection.time, "sleep", lambda _: None)
    calls = []

    @retry_dropped
    def write() -> str:
        calls.append(1)
        if len(calls) < 3:
            raise dropped()
        return "saved"

    assert write() == "saved"
    assert len(calls) == 3


def test_other_database_errors_are_not_retried(monkeypatch):
    monkeypatch.setattr(connection.time, "sleep", lambda _: None)
    calls = []

    @retry_dropped
    def write() -> None:
        calls.append(1)
        raise OperationalError("UPDATE jobs", {}, Exception("deadlock detected"))

    with pytest.raises(OperationalError):
        write()
    assert len(calls) == 1

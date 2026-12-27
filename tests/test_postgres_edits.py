import os
import uuid

import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from kalam.adapters.postgres.edits import PostgresEditLog
from kalam.adapters.postgres.tables import TranslationEditRow
from kalam.domain.translate_edits import EditSource, TranslationEdit

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="needs DATABASE_URL")


def test_an_edit_is_stored_with_its_context_and_read_back_newest_first():
    from kalam.config import database_url

    log = PostgresEditLog(database_url())
    job = f"test-{uuid.uuid4().hex}"
    try:
        for index, word in enumerate(("بيطول", "غالي")):
            log.add(
                TranslationEdit(
                    uuid.uuid4().hex,
                    job,
                    "en",
                    "phrase",
                    word,
                    f"new{index}",
                    EditSource.SUGGESTION,
                    "before",
                    "after",
                )
            )
        found = log.recent(10, job)

        assert [e.to_word for e in found] == ["new1", "new0"]
        assert found[0].created_at and found[0].source is EditSource.SUGGESTION
    finally:
        with Session(log.engine) as session, session.begin():
            session.execute(delete(TranslationEditRow).where(TranslationEditRow.job_id == job))

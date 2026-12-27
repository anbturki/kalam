import os
import uuid

import pytest

from kalam.adapters.postgres.teleprompter import PostgresScriptStore
from kalam.domain.teleprompter import Script, StaleRevisionError, first_manifest

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="needs DATABASE_URL")


@pytest.fixture
def store():
    from kalam.config import database_url

    scripts = PostgresScriptStore(database_url())
    slug = f"test-{uuid.uuid4().hex[:12]}"
    yield scripts, slug
    scripts.delete(slug)


def test_a_save_bumps_the_revision_and_refuses_a_stale_one(store):
    scripts, slug = store
    created = scripts.create(Script(slug, "Title", first_manifest(slug, "Title", ["one"])))
    assert created.revision == 1

    renamed = {**created.manifest, "title": "Renamed"}
    saved = scripts.save(slug, renamed, 1)
    assert (saved.revision, saved.title) == (2, "Renamed")
    with pytest.raises(StaleRevisionError):
        scripts.save(slug, renamed, 1)

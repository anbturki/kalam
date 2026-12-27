# Contributing

Open an issue before a large change. [Development](https://kalam.aliturki.com/docs/development) explains how to run a clone and which generated files to refresh.

Before a pull request:

```
uv run ruff check
uv run pytest
```

The database tests run only when `DATABASE_URL` is set. Use an empty Postgres with pgvector, never your own library.

Do not include transcripts of other people's recordings.

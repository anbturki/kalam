import asyncio
import shutil
import uuid
from collections.abc import Sequence
from pathlib import Path

from fastapi import HTTPException, UploadFile
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from kalam.application.jobs import Job, JobKind
from kalam.application.own_files import file_kind

IMPORTS_PATH = "/imports"
MEGABYTE = 1024 * 1024
MAX_OTHER_BODY_MB = 10
TOO_LARGE = 413


def too_large(limit_mb: int) -> str:
    return f"larger than the limit of {limit_mb} MB"


class BodyLimitMiddleware:
    """Stops reading a request once it is over the limit, before it fills the disk or the memory."""

    def __init__(self, app: ASGIApp, max_upload_mb: int) -> None:
        self.app = app
        self.max_upload_mb = max_upload_mb

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit_mb = self.max_upload_mb if scope["path"] == IMPORTS_PATH else MAX_OTHER_BODY_MB
        limit = limit_mb * MEGABYTE
        announced = Headers(scope=scope).get("content-length", "")
        if announced.isdigit() and int(announced) > limit:
            await JSONResponse({"detail": too_large(limit_mb)}, status_code=TOO_LARGE)(scope, receive, send)
            return
        read = 0

        async def counted() -> Message:
            nonlocal read
            message = await receive()
            read += len(message.get("body", b""))
            if read > limit:
                raise HTTPException(status_code=TOO_LARGE, detail=too_large(limit_mb))
            return message

        await self.app(scope, counted, send)


def safe_name(upload: UploadFile) -> Path:
    return Path(Path(upload.filename or "upload").name)


def write_upload(upload: UploadFile, destination: Path) -> None:
    with destination.open("wb") as file:
        shutil.copyfileobj(upload.file, file)


async def save_uploads(uploads: Sequence[UploadFile], folder: Path) -> list[Path]:
    names = [safe_name(upload) for upload in uploads]
    for name in names:
        file_kind(name)
    folder.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    try:
        for upload, name in zip(uploads, names, strict=True):
            saved.append(folder / uuid.uuid4().hex[:8] / name)
            saved[-1].parent.mkdir()
            await asyncio.to_thread(write_upload, upload, saved[-1])
    except BaseException:
        delete_uploads(saved, folder)
        raise
    return saved


def delete_uploads(paths: Sequence[Path], folder: Path) -> None:
    for path in paths:
        if path.parent.parent == folder:
            shutil.rmtree(path.parent, ignore_errors=True)


def delete_job_uploads(job: Job, folder: Path) -> None:
    files = job.request.get("files")
    if job.kind is JobKind.IMPORT and isinstance(files, list):
        delete_uploads([Path(str(path)) for path in files], folder)


def delete_leftovers(folder: Path) -> None:
    """An import never continues after a restart, so no file here is still needed when the API starts."""
    if folder.is_dir() and not folder.is_symlink():
        for path in folder.iterdir():
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)

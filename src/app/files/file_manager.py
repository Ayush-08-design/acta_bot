import asyncio
import hashlib
import mimetypes
import uuid
from collections.abc import AsyncGenerator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import anyio


class FileStorageError(Exception):
    pass


class FileSizeLimitExceededError(FileStorageError):
    pass


class FileNotFoundError(FileStorageError):
    pass


class InvalidFileTypeError(FileStorageError):
    pass


@dataclass(frozen=True)
class FileMetadata:
    file_id: str
    current_path: Path
    content_type: str
    size_bytes: int
    file_hash: str
    uploaded_at_utc: str
    user_id: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class AsyncFileManager:
    _obj = None

    def __new__(cls):
        if not cls._obj:
            cls._obj = super().__new__(cls)
        return cls._obj

    def __init__(
        self,
        storage_dir: str = "./file_storage",
        max_file_size_bytes: int = 10 * 1024 * 1024,  # 10 MB
        allowed_extensions: set | None = None,
        chunk_size: int = 64 * 1024,  # 64 KB read buffer
    ):
        if hasattr(self, "initialized"):
            return
        self.storage_dir = Path(storage_dir).resolve()
        self.max_file_size = max_file_size_bytes
        self.chunk_size = chunk_size
        self.allowed_extensions = allowed_extensions or {
            ".pdf",
            ".txt",
            ".csv",
            ".docx",
            ".json",
        }

        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self.initialized = True

    def _sanitize_filename(self, filename: str) -> str:
        clean_name = Path(filename).name
        return clean_name.replace("\x00", "").strip()

    def _validate_extension(self, filename: str) -> str:
        ext = Path(filename).suffix.lower()
        if not ext or ext not in self.allowed_extensions:
            raise InvalidFileTypeError(
                f"File extension '{ext}' is not permitted. Allowed: {sorted(self.allowed_extensions)}"
            )
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type or "application/octet-stream"

    async def save_stream(
        self,
        stream_generator: AsyncGenerator[bytes, None],
        original_filename: str,
        user_id: str | None = None,
    ) -> FileMetadata:

        clean_name = self._sanitize_filename(original_filename)
        mime_type = self._validate_extension(clean_name)

        file_id = str(uuid.uuid4())

        ext = Path(clean_name).suffix.lower()
        stored_filename = f"{file_id}{ext}"
        target_path = self.storage_dir / stored_filename

        hasher = hashlib.sha256()
        total_bytes = 0

        try:
            async with await anyio.open_file(target_path, "wb") as dest_file:
                async for chunk in stream_generator:
                    total_bytes += len(chunk)
                    if total_bytes > self.max_file_size:
                        raise FileSizeLimitExceededError(
                            f"File exceeded max limit of {self.max_file_size} bytes."
                        )
                    hasher.update(chunk)
                    await dest_file.write(chunk)
        except Exception:
            # Clean up orphaned files if upload fails or is aborted
            if target_path.exists():
                await asyncio.to_thread(target_path.unlink)
            raise

        metadata = FileMetadata(
            file_id=file_id,
            current_path=target_path,
            content_type=mime_type,
            size_bytes=total_bytes,
            file_hash=hasher.hexdigest(),
            uploaded_at_utc=datetime.now(UTC).isoformat(),
            user_id=user_id,
        )

        return metadata

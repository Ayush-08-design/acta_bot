from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    String,
    delete,
    func,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
)


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    owner_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
    )


# Repository Class
class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self, user_id: str, file_hash: str, filename: str, doc_id: str | None = None
    ) -> Document:
        """Create and persist a new document."""
        doc = Document(
            owner_id=user_id,
            file_hash=file_hash,
            original_filename=filename,
        )
        if doc_id:
            doc.id = doc_id

        self.session.add(doc)
        await self.session.commit()
        await self.session.refresh(doc)
        return doc

    async def get_by_id(self, doc_id: str) -> Document | None:
        """Fetch a single document by its ID."""
        stmt = select(Document).where(Document.id == doc_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_by_owner(
        self, user_id: str, limit: int = 50, offset: int = 0
    ) -> Sequence[Document]:
        """Fetch paginated documents for a specific user."""
        stmt = (
            select(Document)
            .where(Document.owner_id == user_id)
            .order_by(Document.uploaded_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def is_duplicate(self, user_id: str, file_hash: str) -> Document | None:
        """Check if a user has already uploaded a file with the exact same hash."""
        user_id = user_id if isinstance(user_id, str) else str(user_id)
        stmt = select(Document).where(
            Document.owner_id == user_id, Document.file_hash == file_hash
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_by_id(self, doc_id: str) -> bool:
        """Delete a document by ID. Returns True if a row was deleted."""
        stmt = delete(Document).where(Document.id == doc_id)
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    async def count_uploaded_today(self, owner_id: str) -> int:
        """Count total files uploaded by a user since 00:00:00 UTC today."""
        now_utc = datetime.now(UTC)
        start_of_today = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
        start_of_tomorrow = start_of_today + timedelta(days=1)

        stmt = select(func.count(Document.id)).where(
            Document.owner_id == owner_id,
            Document.uploaded_at >= start_of_today,
            Document.uploaded_at < start_of_tomorrow,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

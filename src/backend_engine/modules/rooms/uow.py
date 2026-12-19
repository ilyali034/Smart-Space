from sqlalchemy.ext.asyncio import AsyncSession

from backend_engine.modules.audit.writer import SqlAlchemyAuditWriter
from backend_engine.modules.rooms.repository import SqlAlchemyRoomRepository
from backend_engine.shared.storage.uow import BaseUnitOfWork


class RoomsUnitOfWork(BaseUnitOfWork):
    rooms: SqlAlchemyRoomRepository
    audit: SqlAlchemyAuditWriter

    def _bind(self, session: AsyncSession) -> None:
        self.rooms = SqlAlchemyRoomRepository(session)
        self.audit = SqlAlchemyAuditWriter(session)

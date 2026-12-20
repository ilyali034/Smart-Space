from sqlalchemy.ext.asyncio import AsyncSession

from backend_engine_python.modules.audit.writer import SqlAlchemyAuditWriter
from backend_engine_python.modules.rooms.repository import SqlAlchemyRoomRepository
from backend_engine_python.shared.storage.uow import BaseUnitOfWork


class RoomsUnitOfWork(BaseUnitOfWork):
    rooms: SqlAlchemyRoomRepository
    audit: SqlAlchemyAuditWriter

    def _bind(self, session: AsyncSession) -> None:
        self.rooms = SqlAlchemyRoomRepository(session)
        self.audit = SqlAlchemyAuditWriter(session)

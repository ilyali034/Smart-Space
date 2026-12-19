from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{3,64}$")]
Name = Annotated[str, StringConstraints(min_length=1, max_length=100, strip_whitespace=True)]


class CreateRoomDto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: Slug
    name: Name


class UpdateRoomDto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name


class RoomDto(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    slug: str
    name: str
    created_at: datetime
    updated_at: datetime

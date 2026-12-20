class RoomError(Exception):
    pass


class RoomNotFound(RoomError):
    def __init__(self, ref: object) -> None:
        super().__init__(f"room not found: {ref}")


class RoomAlreadyExists(RoomError):
    def __init__(self, slug: str) -> None:
        super().__init__(f"room with slug '{slug}' already exists")
        self.slug = slug


class RoomRepositoryError(RoomError):
    pass

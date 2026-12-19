from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"
    VIEWER = "viewer"
    GATEWAY = "gateway"  # service token for MQTT gateway


class Permission(StrEnum):
    DEVICE_READ = "device:read"
    DEVICE_WRITE = "device:write"
    DEVICE_DELETE = "device:delete"
    DEVICE_REPORT = "device:report"
    COMMAND_CREATE = "command:create"
    COMMAND_READ = "command:read"
    COMMAND_CONFIRM = "command:confirm"
    SYSTEM_EMERGENCY = "system:emergency"
    AUDIT_READ = "audit:read"
    ROOM_READ = "room:read"
    ROOM_WRITE = "room:write"
    ROOM_DELETE = "room:delete"


_ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.ADMIN: frozenset(Permission),
    Role.USER: frozenset({Permission.DEVICE_READ, Permission.DEVICE_WRITE, Permission.COMMAND_CREATE, Permission.COMMAND_READ, Permission.COMMAND_CONFIRM, Permission.ROOM_READ, Permission.ROOM_WRITE}),
    Role.VIEWER: frozenset({Permission.DEVICE_READ, Permission.ROOM_READ}),
    Role.GATEWAY: frozenset({Permission.DEVICE_READ, Permission.DEVICE_REPORT, Permission.ROOM_READ}),
}


class AuthError(Exception): ...
class Unauthenticated(AuthError): ...
class Forbidden(AuthError):
    def __init__(self, permission: Permission) -> None:
        super().__init__(f"missing permission: {permission}")


@dataclass(frozen=True, slots=True)
class Principal:
    id: str
    role: Role

    def can(self, permission: Permission) -> bool:
        return permission in _ROLE_PERMISSIONS[self.role]


def require(principal: Principal, permission: Permission) -> None:
    if not principal.can(permission):
        raise Forbidden(permission)
package backend.src.main.java.com.smartspace.backend.shared;

import java.util.EnumSet;
import java.util.Map;
import java.util.Set;

public record Principal(String id, Role role) {

    private static final Map<Role, Set<Permission>> ROLE_PERMISSIONS = Map.of(
            Role.ADMIN, EnumSet.allOf(Permission.class),
            Role.USER, EnumSet.of(
                    Permission.DEVICE_READ, Permission.DEVICE_WRITE,
                    Permission.COMMAND_CREATE, Permission.COMMAND_READ, Permission.COMMAND_CONFIRM,
                    Permission.ROOM_READ, Permission.ROOM_WRITE
            ),
            Role.VIEWER, EnumSet.of(Permission.DEVICE_READ, Permission.ROOM_READ),
            Role.GATEWAY, EnumSet.of(Permission.DEVICE_READ, Permission.DEVICE_REPORT, Permission.ROOM_READ)
    );

    public boolean can(Permission permission) {
        return ROLE_PERMISSIONS.getOrDefault(this.role, Set.of()).contains(permission);
    }

    public void require(Permission permission) {
        if (!can(permission)) {
            throw new ForbiddenException(permission);
        }
    }
}

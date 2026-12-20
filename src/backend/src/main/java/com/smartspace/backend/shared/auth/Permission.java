package backend.src.main.java.com.smartspace.backend.shared;

import com.fasterxml.jackson.annotation.JsonValue;

public enum Permission {
    DEVICE_READ("device:read"),
    DEVICE_WRITE("device:write"),
    DEVICE_DELETE("device:delete"),
    DEVICE_REPORT("device:report"),
    COMMAND_CREATE("command:create"),
    COMMAND_READ("command:read"),
    COMMAND_CONFIRM("command:confirm"),
    SYSTEM_EMERGENCY("system:emergency"),
    AUDIT_READ("audit:read"),
    ROOM_READ("room:read"),
    ROOM_WRITE("room:write"),
    ROOM_DELETE("room:delete");

    private final String value;

    Permission(String value) {
        this.value = value;
    }

    @JsonValue
    public String getValue() {
        return value;
    }
}

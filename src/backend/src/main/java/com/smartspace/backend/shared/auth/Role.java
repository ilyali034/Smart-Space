package backend.src.main.java.com.smartspace.backend.shared;

import com.fasterxml.jackson.annotation.JsonValue;
import java.util.Arrays;

public enum Role {
    ADMIN("admin"),
    USER("user"),
    VIEWER("viewer"),
    GATEWAY("gateway"); 

    private final String value;

    Role(String value) {
        this.value = value;
    }

    @JsonValue
    public String getValue() {
        return value;
    }

    public static Role fromValue(String value) {
        return Arrays.stream(values())
                .filter(r -> r.value.equals(value))
                .findFirst()
                .orElseThrow(() -> new IllegalArgumentException("Unknown role: " + value));
    }
}

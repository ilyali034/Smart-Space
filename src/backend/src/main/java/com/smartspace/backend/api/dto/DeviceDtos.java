package com.smartspace.backend.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

public final class DeviceDtos {
    private DeviceDtos() {}

    public enum DeviceType {
        TEMPERATURE_SENSOR, HUMIDITY_SENSOR, MOTION_SENSOR, LIGHT_SENSOR, DOOR_SENSOR,
        WINDOW_SENSOR, SMART_LIGHT, SMART_RELAY, SMART_PLUG, SMART_SPEAKER, CUSTOM;

        @com.fasterxml.jackson.annotation.JsonValue
        public String value() { return name().toLowerCase(java.util.Locale.ROOT); }

        @com.fasterxml.jackson.annotation.JsonCreator
        public static DeviceType fromValue(String value) {
            return valueOf(value.toUpperCase(java.util.Locale.ROOT));
        }
    }

    public enum Availability {
        ONLINE, OFFLINE, UNKNOWN;
        @com.fasterxml.jackson.annotation.JsonValue
        public String value() { return name().toLowerCase(java.util.Locale.ROOT); }
        @com.fasterxml.jackson.annotation.JsonCreator
        public static Availability fromValue(String value) { return valueOf(value.toUpperCase(java.util.Locale.ROOT)); }
    }

    public record CreateRequest(
            @NotBlank @Pattern(regexp = "^[a-z0-9_]{3,64}$") String slug,
            @NotBlank @Size(max = 100) String name,
            @NotNull DeviceType type,
            UUID roomId,
            @Size(max = 32) List<@NotBlank String> capabilities) {}

    public record AvailabilityRequest(@NotNull Availability availability, OffsetDateTime seenAt) {}

    public record StateRequest(@NotNull @Size(min = 1, max = 64) Map<String, Object> state, OffsetDateTime seenAt) {}

    public record Response(UUID id, String slug, String name, DeviceType type, UUID roomId,
                           Boolean enabled, Availability availability, List<String> capabilities,
                           Map<String, Object> state, String firmwareVersion, OffsetDateTime lastSeenAt) {}
}
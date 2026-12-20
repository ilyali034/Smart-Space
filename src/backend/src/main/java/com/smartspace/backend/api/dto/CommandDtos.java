package com.smartspace.backend.api.dto;

import com.smartspace.backend.entities.CommandStatus;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonValue;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

public final class CommandDtos {
    private CommandDtos() {}

    public enum Source {
        API, AI, AUTOMATION;
        @JsonValue public String value() { return name().toLowerCase(java.util.Locale.ROOT); }
        @JsonCreator public static Source fromValue(String value) { return valueOf(value.toUpperCase(java.util.Locale.ROOT)); }
    }

    public record SubmitRequest(@NotNull UUID commandId, @NotBlank String action,
                                Map<String, Object> parameters, Source source) {}
    public record AckRequest(@NotNull UUID deviceId, boolean ok) {}
    public record Response(UUID id, UUID commandId, UUID deviceId, String action,
                           Map<String, Object> parameters, CommandStatus status, Source source,
                           String requestedBy, List<String> decisionReasons, UUID correlationId,
                           OffsetDateTime createdAt, OffsetDateTime updatedAt,
                           OffsetDateTime expiresAt, OffsetDateTime dispatchedAt, OffsetDateTime ackedAt) {}
}
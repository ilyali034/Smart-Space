package com.smartspace.backend.entities;

import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonValue;
import java.util.Map;
import java.util.Set;

public enum CommandStatus {
    PENDING("pending"),
    APPROVED("approved"),
    REJECTED("rejected"),
    AWAITING_CONFIRMATION("awaiting_confirmation"),
    EXPIRED("expired"),
    CANCELLED("cancelled"),
    DISPATCHED("dispatched"),
    ACKNOWLEDGED("acknowledged"),
    FAILED("failed"),
    TIMED_OUT("timed_out");

    private final String value;

    CommandStatus(String value) {
        this.value = value;
    }

    @JsonValue
    public String getValue() {
        return value;
    }

    @JsonCreator
    public static CommandStatus fromValue(String value) {
        for (CommandStatus status : values()) {
            if (status.value.equals(value)) {
                return status;
            }
        }
        throw new IllegalArgumentException("Unknown CommandStatus: " + value);
    }

    private static final Set<CommandStatus> TERMINAL_STATUSES = Set.of(
        REJECTED, EXPIRED, CANCELLED, ACKNOWLEDGED, FAILED, TIMED_OUT
    );

    private static final Map<CommandStatus, Set<CommandStatus>> TRANSITIONS = Map.of(
        PENDING, Set.of(APPROVED, REJECTED, AWAITING_CONFIRMATION),
        AWAITING_CONFIRMATION, Set.of(APPROVED, REJECTED, EXPIRED, CANCELLED),
        APPROVED, Set.of(DISPATCHED, ACKNOWLEDGED, FAILED, CANCELLED),
        DISPATCHED, Set.of(ACKNOWLEDGED, FAILED, TIMED_OUT)
    );

    public boolean isTerminal() {
        return TERMINAL_STATUSES.contains(this);
    }

    public boolean canTransitionTo(CommandStatus next) {
        return TRANSITIONS.getOrDefault(this, Set.of()).contains(next);
    }
}

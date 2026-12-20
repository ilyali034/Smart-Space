package com.smartspace.backend.shared.events;

import java.time.Instant;
import java.util.UUID;

public abstract class Event {

    private final UUID eventId;
    private final UUID correlationId;
    private final Instant occurredAt;

    protected Event() {
        this(UUID.randomUUID(), null, Instant.now());
    }

    protected Event(UUID eventId, UUID correlationId, Instant occurredAt) {
        this.eventId = eventId;
        this.correlationId = correlationId;
        this.occurredAt = occurredAt;
    }

    public UUID getEventId() {
        return eventId;
    }

    public UUID getCorrelationId() {
        return correlationId;
    }

    public Instant getOccurredAt() {
        return occurredAt;
    }
}
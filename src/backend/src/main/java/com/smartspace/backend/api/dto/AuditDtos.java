package com.smartspace.backend.api.dto;

import java.time.OffsetDateTime;
import java.util.Map;
import java.util.UUID;

public final class AuditDtos {
    private AuditDtos() {}
    public record Entry(UUID id, OffsetDateTime occurredAt, String actor, String action,
                        String target, UUID correlationId, Map<String, Object> details) {}
    public record Activity(UUID id, OffsetDateTime occurredAt, String kind, String action,
                           String actor, String target, String summary, UUID correlationId,
                           Map<String, Object> details) {}
}
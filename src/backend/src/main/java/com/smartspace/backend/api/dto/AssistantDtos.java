package com.smartspace.backend.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.List;
import java.util.Map;
import java.util.UUID;

public final class AssistantDtos {
    private AssistantDtos() {}
    public record Request(@NotBlank @Size(max = 2000) String text, UUID sessionId) {}
    public record CommandExecution(String commandId, String slug, String action, Map<String, Object> parameters,
                                   boolean ok, String status, List<String> reasons, String error) {}
    public record Response(String text, List<CommandExecution> commands, int steps, UUID sessionId,
                           List<String> pendingConfirmation) {}
}
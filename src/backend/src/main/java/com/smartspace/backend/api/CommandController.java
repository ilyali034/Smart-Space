package com.smartspace.backend.api;

import com.smartspace.backend.api.dto.CommandDtos;
import com.smartspace.backend.entities.CommandStatus;
import com.smartspace.backend.services.CommandService;
import com.smartspace.backend.shared.auth.Principal;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@Validated
@RequestMapping("/api/v1")
public class CommandController {
    private final CommandService commands;
    public CommandController(CommandService commands) { this.commands = commands; }

    @PostMapping("/devices/{slug}/command")
    @ResponseStatus(HttpStatus.CREATED)
    public CommandDtos.Response submit(@AuthenticationPrincipal Principal actor, @PathVariable String slug,
            @Valid @RequestBody CommandDtos.SubmitRequest request,
            @RequestHeader(value = "X-Correlation-ID", required = false) UUID correlationId) {
        return commands.submit(actor, slug, request, correlationId);
    }

    @GetMapping("/commands")
    public List<CommandDtos.Response> list(@AuthenticationPrincipal Principal actor,
            @RequestParam(required = false) String status, @RequestParam(required = false) String device,
            @RequestParam(defaultValue = "100") @Min(1) @Max(500) int limit,
            @RequestParam(defaultValue = "0") @Min(0) int offset) {
        return commands.list(actor, status == null ? null : CommandStatus.fromValue(status), device, limit, offset);
    }

    @GetMapping("/commands/{commandId}")
    public CommandDtos.Response get(@AuthenticationPrincipal Principal actor, @PathVariable UUID commandId) {
        return commands.get(actor, commandId);
    }

    @PostMapping("/commands/{commandId}/confirm")
    public CommandDtos.Response confirm(@AuthenticationPrincipal Principal actor, @PathVariable UUID commandId) {
        return commands.confirm(actor, commandId);
    }

    @PostMapping("/commands/{commandId}/reject")
    public CommandDtos.Response reject(@AuthenticationPrincipal Principal actor, @PathVariable UUID commandId) {
        return commands.reject(actor, commandId);
    }

    @PostMapping("/commands/{commandId}/cancel")
    public CommandDtos.Response cancel(@AuthenticationPrincipal Principal actor, @PathVariable UUID commandId) {
        return commands.cancel(actor, commandId);
    }

    @PostMapping("/commands/{commandId}/ack")
    public CommandDtos.Response acknowledge(@AuthenticationPrincipal Principal actor, @PathVariable UUID commandId,
            @Valid @RequestBody CommandDtos.AckRequest request) { return commands.acknowledge(actor, commandId, request); }

    @PostMapping("/system/emergency-stop")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void emergencyStop(@AuthenticationPrincipal Principal actor) { commands.emergencyStop(actor, true); }

    @PostMapping("/system/emergency-stop/clear")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void clearEmergencyStop(@AuthenticationPrincipal Principal actor) { commands.emergencyStop(actor, false); }
}
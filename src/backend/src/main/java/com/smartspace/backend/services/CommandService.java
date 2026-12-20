package com.smartspace.backend.services;

import com.smartspace.backend.api.dto.CommandDtos;
import com.smartspace.backend.entities.CommandEntity;
import com.smartspace.backend.entities.CommandStatus;
import com.smartspace.backend.entities.DeviceEntity;
import com.smartspace.backend.entities.SystemStateEntity;
import com.smartspace.backend.repositories.CommandRepository;
import com.smartspace.backend.repositories.DeviceRepository;
import com.smartspace.backend.repositories.SystemStateRepository;
import com.smartspace.backend.shared.OffsetPageRequest;
import com.smartspace.backend.shared.auth.Permission;
import com.smartspace.backend.shared.auth.Principal;
import com.smartspace.backend.shared.auth.Role;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

@Service
public class CommandService {
    private static final UUID UNKNOWN_DEVICE_ID = new UUID(0L, 0L);
    private static final Set<CommandStatus> ACTIVE_STATUSES = Set.of(CommandStatus.PENDING, CommandStatus.APPROVED,
            CommandStatus.AWAITING_CONFIRMATION, CommandStatus.DISPATCHED);
    private final CommandRepository commands;
    private final DeviceRepository devices;
    private final SystemStateRepository states;
    private final AuditService audit;
    private final MqttCommandDispatcher dispatcher;
    private final int rateLimit;
    private final TransactionTemplate transactions;

    public CommandService(CommandRepository commands, DeviceRepository devices, SystemStateRepository states,
                          AuditService audit, MqttCommandDispatcher dispatcher,
                          @Value("${smartspace.command.rate-limit:100}") int rateLimit,
                          PlatformTransactionManager transactionManager) {
        this.commands = commands; this.devices = devices; this.states = states; this.audit = audit;
        this.dispatcher = dispatcher; this.rateLimit = rateLimit;
        this.transactions = new TransactionTemplate(transactionManager);
    }

    public CommandDtos.Response submit(Principal actor, String deviceSlug, CommandDtos.SubmitRequest request, UUID correlationId) {
        SubmitResult result = transactions.execute(status -> submitInTransaction(actor, deviceSlug, request, correlationId));
        if (result == null) throw new IllegalStateException("command transaction returned no result");
        if (result.dispatchAfterCommit()) dispatchAfterCommit(request.commandId());
        return transactions.execute(status -> commands.findByCommandId(request.commandId()).map(this::toResponse)
                .orElse(result.response()));
    }

    private SubmitResult submitInTransaction(Principal actor, String deviceSlug, CommandDtos.SubmitRequest request, UUID correlationId) {
        actor.require(Permission.COMMAND_CREATE);
        CommandDtos.Source source = request.source() == null ? CommandDtos.Source.API : request.source();
        Map<String, Object> parameters = request.parameters() == null ? Map.of() : request.parameters();
        CommandEntity previous = commands.findByCommandIdForUpdate(request.commandId()).orElse(null);
        if (previous != null) {
            DeviceEntity previousDevice = devices.findById(previous.getDeviceId()).orElse(null);
            boolean same = previousDevice != null && previousDevice.getSlug().equals(deviceSlug)
                    && previous.getAction().equals(request.action()) && previous.getParameters().equals(parameters)
                    && previous.getSource().equals(source.value());
            if (!same) throw ApiException.conflict("command id already used with a different request: " + request.commandId());
            return new SubmitResult(toResponse(previous), false);
        }

        DeviceEntity device = devices.findBySlug(deviceSlug).orElse(null);
        SystemStateEntity state = globalState();
        OffsetDateTime now = OffsetDateTime.now();
        long recentCount = device == null ? 0 : commands.countByDeviceIdAndCreatedAtGreaterThanEqual(device.getId(), now.minusMinutes(1));
        List<CommandEntity> conflicts = device == null ? List.of() : findOpposingCommands(device.getId(), request.action());
        List<String> reasons = evaluate(request.action(), parameters, source, device, state, recentCount, conflicts);
        CommandStatus outcome = !reasons.isEmpty() && "risky_action".equals(reasons.getFirst())
                ? CommandStatus.AWAITING_CONFIRMATION
                : reasons.isEmpty() ? CommandStatus.APPROVED : CommandStatus.REJECTED;
        // Risk rules may accumulate confirmation reasons; later reject rules always override confirmation.
        if (isHardReject(request.action(), parameters, source, device, state, recentCount, conflicts)) outcome = CommandStatus.REJECTED;

        CommandEntity command = new CommandEntity();
        command.setCommandId(request.commandId());
        command.setDeviceId(device == null ? UNKNOWN_DEVICE_ID : device.getId());
        command.setAction(request.action());
        command.setParameters(new HashMap<>(parameters));
        command.setStatus(CommandStatus.PENDING);
        command.setSource(source.value());
        command.setRequestedBy(actor.id());
        command.setDecisionReasons(reasons);
        command.setCorrelationId(correlationId);
        if (outcome == CommandStatus.AWAITING_CONFIRMATION) command.setExpiresAt(now.plusSeconds(60));
        command = commands.saveAndFlush(command);
        command.transitionStatus(outcome);
        audit.record(actor.id(), "command.submit", request.commandId().toString(), correlationId,
                Map.of("status", outcome.getValue(), "action", request.action(), "device", deviceSlug, "reasons", reasons));
        return new SubmitResult(toResponse(command), outcome == CommandStatus.APPROVED);
    }

    @Transactional(readOnly = true)
    public CommandDtos.Response get(Principal actor, UUID commandId) {
        actor.require(Permission.COMMAND_READ);
        return commands.findByCommandId(commandId).map(this::toResponse)
                .orElseThrow(() -> ApiException.notFound("command not found: " + commandId));
    }

    @Transactional(readOnly = true)
    public List<CommandDtos.Response> list(Principal actor, CommandStatus status, String deviceSlug, int limit, int offset) {
        actor.require(Permission.COMMAND_READ);
        UUID deviceId = null;
        if (deviceSlug != null) {
            DeviceEntity device = devices.findBySlug(deviceSlug).orElse(null);
            if (device == null) return List.of();
            deviceId = device.getId();
        }
        return commands.findFiltered(status, deviceId, OffsetPageRequest.of(limit, offset)).stream().map(this::toResponse).toList();
    }

    public CommandDtos.Response confirm(Principal actor, UUID commandId) {
        CommandDtos.Response updated = transactions.execute(status -> confirmInTransaction(actor, commandId));
        if (updated != null && updated.status() == CommandStatus.APPROVED) dispatchAfterCommit(commandId);
        return transactions.execute(status -> commands.findByCommandId(commandId).map(this::toResponse).orElse(updated));
    }

    private CommandDtos.Response confirmInTransaction(Principal actor, UUID commandId) {
        actor.require(Permission.COMMAND_CONFIRM);
        requireHuman(actor);
        CommandEntity command = getLocked(commandId);
        if (command.getExpiresAt() != null && !command.getExpiresAt().isAfter(OffsetDateTime.now())) command.transitionStatus(CommandStatus.EXPIRED);
        else command.transitionStatus(CommandStatus.APPROVED);
        audit.record(actor.id(), "command.confirm", commandId.toString(), null, Map.of("status", command.getStatus().getValue()));
        return toResponse(command);
    }

    @Transactional
    public CommandDtos.Response reject(Principal actor, UUID commandId) {
        actor.require(Permission.COMMAND_CONFIRM);
        requireHuman(actor);
        CommandEntity command = getLocked(commandId);
        command.transitionStatus(CommandStatus.REJECTED);
        audit.record(actor.id(), "command.reject", commandId.toString(), null, Map.of());
        return toResponse(command);
    }

    @Transactional
    public CommandDtos.Response cancel(Principal actor, UUID commandId) {
        actor.require(Permission.COMMAND_CONFIRM);
        CommandEntity command = getLocked(commandId);
        command.transitionStatus(CommandStatus.CANCELLED);
        audit.record(actor.id(), "command.cancel", commandId.toString(), null, Map.of());
        return toResponse(command);
    }

    @Transactional
    public CommandDtos.Response acknowledge(Principal actor, UUID commandId, CommandDtos.AckRequest request) {
        actor.require(Permission.DEVICE_REPORT);
        CommandEntity command = getLocked(commandId);
        if (!command.getDeviceId().equals(request.deviceId())
                || !(command.getStatus() == CommandStatus.APPROVED || command.getStatus() == CommandStatus.DISPATCHED))
            throw ApiException.conflict("command acknowledgement conflicts with current state: " + commandId);
        command.transitionStatus(request.ok() ? CommandStatus.ACKNOWLEDGED : CommandStatus.FAILED);
        command.setAckedAt(OffsetDateTime.now());
        audit.record(actor.id(), request.ok() ? "command.ack" : "command.ack_failed", commandId.toString(), null,
                Map.of("status", command.getStatus().getValue()));
        return toResponse(command);
    }

    @Transactional
    public void emergencyStop(Principal actor, boolean active) {
        actor.require(Permission.SYSTEM_EMERGENCY);
        SystemStateEntity state = globalState();
        state.setEmergencyStop(active);
        if (active) {
            var pending = commands.claimByStatusForUpdateSkipLocked(CommandStatus.AWAITING_CONFIRMATION, OffsetPageRequest.of(500, 0));
            for (CommandEntity command : pending) command.transitionStatus(CommandStatus.CANCELLED);
        }
        audit.record(actor.id(), active ? "system.emergency_stop.activate" : "system.emergency_stop.clear", "global", null, Map.of());
    }

    @Transactional
    public int expireConfirmations() {
        var pending = commands.claimByStatusForUpdateSkipLocked(CommandStatus.AWAITING_CONFIRMATION, OffsetPageRequest.of(500, 0));
        int count = 0;
        OffsetDateTime now = OffsetDateTime.now();
        for (CommandEntity command : pending) if (command.getExpiresAt() != null && !command.getExpiresAt().isAfter(now)) {
            command.transitionStatus(CommandStatus.EXPIRED); count++;
        }
        return count;
    }

    @Transactional
    public int timeoutDispatched(int seconds) {
        var rows = commands.claimDispatchedBeforeForUpdateSkipLocked(CommandStatus.DISPATCHED,
                OffsetDateTime.now().minusSeconds(seconds), OffsetPageRequest.of(500, 0));
        rows.forEach(command -> command.transitionStatus(CommandStatus.TIMED_OUT));
        return rows.size();
    }

    public int redeliverApproved(int ageSeconds) {
        List<UUID> approvedIds = transactions.execute(status -> (ageSeconds <= 0
                ? commands.findByStatusOrderByCreatedAtAsc(CommandStatus.APPROVED, OffsetPageRequest.of(100, 0))
                : commands.findByStatusAndUpdatedAtBeforeOrderByUpdatedAtAsc(CommandStatus.APPROVED,
                    OffsetDateTime.now().minusSeconds(ageSeconds), OffsetPageRequest.of(100, 0)))
                .stream().map(CommandEntity::getCommandId).toList());
        if (approvedIds == null) return 0;
        approvedIds.forEach(this::dispatchAfterCommit);
        return approvedIds.size();
    }

    private void dispatchAfterCommit(UUID commandId) {
        transactions.execute(status -> {
            // Serialize dispatch with emergency-stop activation by holding the global-state row lock
            // through publish and status persistence. A stop that wins the lock fences this command.
            SystemStateEntity systemState = globalState();
            CommandEntity command = commands.findByCommandIdForUpdate(commandId).orElse(null);
            if (command == null || command.getStatus() != CommandStatus.APPROVED) return null;
            if (Boolean.TRUE.equals(systemState.getEmergencyStop())) {
                command.transitionStatus(CommandStatus.CANCELLED);
                audit.record("system", "command.cancelled_emergency_stop", commandId.toString(), command.getCorrelationId(),
                        Map.of("action", command.getAction()));
                return null;
            }
            try {
                dispatcher.dispatch(command);
                // ACK handlers wait on the command lock; once committed, they observe DISPATCHED.
                if (command.getStatus() == CommandStatus.APPROVED) {
                    command.transitionStatus(CommandStatus.DISPATCHED);
                    command.setDispatchedAt(OffsetDateTime.now());
                }
            } catch (Exception ex) {
                if (command.getStatus() == CommandStatus.APPROVED || command.getStatus() == CommandStatus.DISPATCHED) {
                    command.transitionStatus(CommandStatus.FAILED);
                    audit.record("system", "command.dispatch_failed", commandId.toString(), null,
                            Map.of("action", command.getAction()));
                }
            }
            return null;
        });
    }

    private CommandEntity getLocked(UUID id) {
        return commands.findByCommandIdForUpdate(id).orElseThrow(() -> ApiException.notFound("command not found: " + id));
    }

    private SystemStateEntity globalState() {
        return states.findByIdForUpdate(SystemStateRepository.GLOBAL_STATE_ID).orElseGet(() -> {
            SystemStateEntity initial = new SystemStateEntity();
            initial.setId(SystemStateRepository.GLOBAL_STATE_ID);
            initial.setEmergencyStop(false);
            return states.saveAndFlush(initial);
        });
    }

    private List<CommandEntity> findOpposingCommands(UUID deviceId, String action) {
        String opposite = switch (action) { case "turn_on" -> "turn_off"; case "turn_off" -> "turn_on"; default -> null; };
        return opposite == null ? List.of() : commands.findByDeviceIdAndActionAndStatusIn(deviceId, opposite, ACTIVE_STATUSES);
    }

    private List<String> evaluate(String action, Map<String, Object> params, CommandDtos.Source source,
                                  DeviceEntity device, SystemStateEntity system, long recentCount, List<CommandEntity> conflicts) {
        if (Boolean.TRUE.equals(system.getEmergencyStop())) return List.of("emergency_stop_active");
        if (device == null) return List.of("device_not_found");
        if (!Boolean.TRUE.equals(device.getEnabled())) return List.of("device_disabled");
        if (!"online".equals(device.getAvailability())) return List.of("device_offline");
        String capability = switch (action) { case "turn_on", "turn_off" -> "on_off"; case "set_brightness" -> "brightness"; default -> null; };
        if (capability == null) return List.of("unknown_action");
        if (!device.getCapabilities().contains(capability)) return List.of("unsupported_action");
        if (!validParameters(action, params)) return List.of("invalid_parameters");
        boolean risky = action.equals("turn_on") && Set.of("smart_relay", "smart_plug").contains(device.getType());
        if (risky && source != CommandDtos.Source.API) return List.of("automated_confirmation_not_allowed");
        if (recentCount >= rateLimit) return List.of("rate_limit_exceeded");
        if (!conflicts.isEmpty()) return List.of("conflicting_command_active");
        return risky ? List.of("risky_action") : List.of();
    }

    private boolean isHardReject(String action, Map<String, Object> params, CommandDtos.Source source, DeviceEntity device,
                                 SystemStateEntity system, long recentCount, List<CommandEntity> conflicts) {
        List<String> reasons = evaluate(action, params, source, device, system, recentCount, conflicts);
        return !reasons.isEmpty() && !reasons.equals(List.of("risky_action"));
    }

    private boolean validParameters(String action, Map<String, Object> params) {
        if (action.equals("turn_on") || action.equals("turn_off")) return params.isEmpty();
        if (!action.equals("set_brightness") || params.size() != 1 || !(params.get("brightness") instanceof Integer brightness)) return false;
        return brightness >= 0 && brightness <= 100;
    }

    private void requireHuman(Principal actor) {
        if (actor.role() != Role.ADMIN && actor.role() != Role.USER) throw ApiException.forbidden("human confirmation required");
    }

    private CommandDtos.Response toResponse(CommandEntity command) {
        CommandDtos.Source source = CommandDtos.Source.fromValue(command.getSource());
        return new CommandDtos.Response(command.getId(), command.getCommandId(), command.getDeviceId(), command.getAction(),
                Collections.unmodifiableMap(new HashMap<>(command.getParameters())), command.getStatus(), source, command.getRequestedBy(),
                List.copyOf(command.getDecisionReasons()), command.getCorrelationId(), command.getCreatedAt(), command.getUpdatedAt(),
                command.getExpiresAt(), command.getDispatchedAt(), command.getAckedAt());
    }

    private record SubmitResult(CommandDtos.Response response, boolean dispatchAfterCommit) {}
}
package com.smartspace.backend;

import com.smartspace.backend.api.dto.CommandDtos;
import com.smartspace.backend.entities.CommandEntity;
import com.smartspace.backend.entities.CommandStatus;
import com.smartspace.backend.entities.DeviceEntity;
import com.smartspace.backend.entities.SystemStateEntity;
import com.smartspace.backend.repositories.CommandRepository;
import com.smartspace.backend.repositories.DeviceRepository;
import com.smartspace.backend.repositories.SystemStateRepository;
import com.smartspace.backend.services.AuditService;
import com.smartspace.backend.services.CommandService;
import com.smartspace.backend.services.MqttCommandDispatcher;
import com.smartspace.backend.shared.auth.Principal;
import com.smartspace.backend.shared.auth.Role;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.SimpleTransactionStatus;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class CommandServiceTest {
    private CommandRepository commands;
    private DeviceRepository devices;
    private SystemStateRepository states;
    private CommandService service;

    @BeforeEach
    void setUp() {
        commands = mock(CommandRepository.class);
        devices = mock(DeviceRepository.class);
        states = mock(SystemStateRepository.class);
        AuditService audit = mock(AuditService.class);
        MqttCommandDispatcher dispatcher = mock(MqttCommandDispatcher.class);
        PlatformTransactionManager transactionManager = mock(PlatformTransactionManager.class);
        when(transactionManager.getTransaction(any(TransactionDefinition.class))).thenReturn(new SimpleTransactionStatus());
        service = new CommandService(commands, devices, states, audit, dispatcher, 100, transactionManager);

        DeviceEntity device = new DeviceEntity();
        device.setId(UUID.randomUUID());
        device.setSlug("kitchen_plug");
        device.setName("Kitchen plug");
        device.setType("smart_plug");
        device.setEnabled(true);
        device.setAvailability("online");
        device.setCapabilities(new ArrayList<>(List.of("on_off")));
        device.setState(Map.of());
        when(devices.findBySlug("kitchen_plug")).thenReturn(Optional.of(device));
        SystemStateEntity state = new SystemStateEntity();
        state.setId("global");
        state.setEmergencyStop(false);
        when(states.findByIdForUpdate("global")).thenReturn(Optional.of(state));
        when(commands.findByCommandIdForUpdate(any(UUID.class))).thenReturn(Optional.empty());
        when(commands.countByDeviceIdAndCreatedAtGreaterThanEqual(any(UUID.class), any())).thenReturn(0L);
        when(commands.findByDeviceIdAndActionAndStatusIn(any(UUID.class), anyString(), anyCollection())).thenReturn(List.of());
        when(commands.saveAndFlush(any(CommandEntity.class))).thenAnswer(invocation -> invocation.getArgument(0));
    }

    @Test
    void riskyManualCommandRequiresConfirmation() {
        CommandDtos.SubmitRequest request = new CommandDtos.SubmitRequest(UUID.randomUUID(), "turn_on", Map.of(), CommandDtos.Source.API);
        CommandDtos.Response result = service.submit(new Principal("user-1", Role.USER), "kitchen_plug", request, null);
        assertEquals(CommandStatus.AWAITING_CONFIRMATION, result.status());
        assertEquals(List.of("risky_action"), result.decisionReasons());
    }

    @Test
    void automatedRiskyCommandIsRejected() {
        CommandDtos.SubmitRequest request = new CommandDtos.SubmitRequest(UUID.randomUUID(), "turn_on", Map.of(), CommandDtos.Source.AI);
        CommandDtos.Response result = service.submit(new Principal("user-1", Role.USER), "kitchen_plug", request, null);
        assertEquals(CommandStatus.REJECTED, result.status());
        assertEquals(List.of("automated_confirmation_not_allowed"), result.decisionReasons());
    }
}
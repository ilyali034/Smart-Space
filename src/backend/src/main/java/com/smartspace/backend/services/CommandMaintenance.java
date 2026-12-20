package com.smartspace.backend.services;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.concurrent.TimeUnit;

@Component
public class CommandMaintenance {
    private static final Logger log = LoggerFactory.getLogger(CommandMaintenance.class);
    private final CommandService commands;
    private final int ackTimeoutSeconds;
    public CommandMaintenance(CommandService commands,
            @org.springframework.beans.factory.annotation.Value("${smartspace.command.ack-timeout-seconds:60}") int ackTimeoutSeconds) {
        this.commands = commands;
        this.ackTimeoutSeconds = ackTimeoutSeconds;
    }

    @Scheduled(fixedDelayString = "${MAINTENANCE_INTERVAL:5}", timeUnit = TimeUnit.SECONDS)
    public void sweep() {
        runSafely("expire confirmations", commands::expireConfirmations);
        runSafely("timeout dispatched commands", () -> commands.timeoutDispatched(ackTimeoutSeconds));
        runSafely("redeliver approved commands", () -> commands.redeliverApproved(5));
    }

    private void runSafely(String operation, java.util.function.IntSupplier task) {
        try {
            int affected = task.getAsInt();
            if (affected > 0) log.info("Command maintenance {}: {}", operation, affected);
        } catch (RuntimeException ex) {
            log.error("Command maintenance failed to {}", operation, ex);
        }
    }
}
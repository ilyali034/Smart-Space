package com.smartspace.backend.services;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class CommandMaintenance {
    private final CommandService commands;
    public CommandMaintenance(CommandService commands) { this.commands = commands; }

    @Scheduled(fixedDelayString = "${smartspace.command.maintenance-interval-ms:5000}")
    public void sweep() {
        try {
            commands.expireConfirmations();
            commands.timeoutDispatched(60);
            commands.redeliverApproved(5);
        } catch (RuntimeException ignored) {
            // A failed sweep must not disable later maintenance attempts.
        }
    }
}
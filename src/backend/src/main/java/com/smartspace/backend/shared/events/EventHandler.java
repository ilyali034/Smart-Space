package com.smartspace.backend.shared.events;

import java.util.concurrent.CompletableFuture;

@FunctionalInterface
public interface EventHandler<E extends Event> {

    CompletableFuture<Void> handle(E event);
}
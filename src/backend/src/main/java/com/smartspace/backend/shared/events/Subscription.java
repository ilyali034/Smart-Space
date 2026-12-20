package com.smartspace.backend.shared.events;

import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.atomic.AtomicLong;

public class Subscription {

    private final EventHandler<Event> handler;

    private final boolean lossy;

    private final BlockingQueue<Event> queue;

    private final AtomicLong dropped = new AtomicLong(0);

    public Subscription(
            EventHandler<Event> handler,
            int maxSize,
            boolean lossy
    ) {
        if (maxSize <= 0) {
            throw new IllegalArgumentException("maxSize must be positive");
        }

        this.handler = handler;
        this.lossy = lossy;
        this.queue = new ArrayBlockingQueue<>(maxSize);
    }

    public EventHandler<Event> getHandler() {
        return handler;
    }

    public BlockingQueue<Event> getQueue() {
        return queue;
    }

    public boolean isLossy() {
        return lossy;
    }

    public long getDropped() {
        return dropped.get();
    }

    public void incrementDropped() {
        dropped.incrementAndGet();
    }
}
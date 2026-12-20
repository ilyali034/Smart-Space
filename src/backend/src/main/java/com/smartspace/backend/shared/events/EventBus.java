package com.smartspace.backend.shared.events;

import java.util.*;
import java.util.concurrent.*;
import java.util.logging.Level;
import java.util.logging.Logger;

public class EventBus implements AutoCloseable {

    private static final Logger log =
            Logger.getLogger(EventBus.class.getName());

    private final Map<Class<? extends Event>, List<Subscription>> subs =
            new ConcurrentHashMap<>();

    private final ExecutorService executor =
            Executors.newCachedThreadPool();

    private final List<Future<?>> workers =
            new CopyOnWriteArrayList<>();

    private volatile boolean running = false;

    // Subscribe

    @SuppressWarnings("unchecked")
    public <E extends Event> void subscribe(
            Class<E> eventType,
            EventHandler<E> handler,
            int maxSize,
            boolean lossy
    ) {
        EventHandler<Event> adaptedHandler =
                event -> handler.handle((E) event);

        Subscription sub = new Subscription(
                adaptedHandler,
                maxSize,
                lossy
        );

        subs.computeIfAbsent(
                eventType,
                key -> new CopyOnWriteArrayList<>()
        ).add(sub);

        if (running) {
            startWorker(sub);
        }
    }

    public <E extends Event> void subscribe(
            Class<E> eventType,
            EventHandler<E> handler
    ) {
        subscribe(eventType, handler, 1000, false);
    }

    // Publish

    public void publish(Event event) throws InterruptedException {

        for (Map.Entry<Class<? extends Event>, List<Subscription>> entry
                : subs.entrySet()) {

            if (!entry.getKey().isInstance(event)) {
                continue;
            }

            for (Subscription sub : entry.getValue()) {

                BlockingQueue<Event> queue = sub.getQueue();

                if (sub.isLossy() && queue.remainingCapacity() == 0) {
                    queue.poll();
                    sub.incrementDropped();
                }

                queue.put(event);
            }
        }
    }

    // Start

    public synchronized void start() {

        if (running) {
            return;
        }

        running = true;

        for (List<Subscription> subscriptions : subs.values()) {
            for (Subscription sub : subscriptions) {
                startWorker(sub);
            }
        }

        log.info("EventBus started");
    }

    // Worker

    private void startWorker(Subscription sub) {

        Future<?> worker = executor.submit(() -> {

            while (running || !sub.getQueue().isEmpty()) {

                try {
                    Event event = sub.getQueue().poll(
                            100,
                            TimeUnit.MILLISECONDS
                    );

                    if (event == null) {
                        continue;
                    }

                    try {
                        sub.getHandler()
                                .handle(event)
                                .join();

                    } catch (CompletionException e) {

                        log.log(
                                Level.SEVERE,
                                "Handler failed: " +
                                        event.getClass().getSimpleName(),
                                e.getCause()
                        );

                    } finally {
                        // Queue item has been processed.
                    }

                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    break;
                }
            }

        });

        workers.add(worker);
    }

    // Stop

    public void stop(double drainTimeoutSeconds) {

        running = false;

        long deadline = System.nanoTime()
                + (long) (drainTimeoutSeconds * 1_000_000_000L);

        for (List<Subscription> subscriptions : subs.values()) {

            for (Subscription sub : subscriptions) {

                while (!sub.getQueue().isEmpty()
                        && System.nanoTime() < deadline) {

                    try {
                        Thread.sleep(10);
                    } catch (InterruptedException e) {
                        Thread.currentThread().interrupt();
                        break;
                    }
                }
            }
        }

        if (System.nanoTime() >= deadline) {
            log.warning("Event bus drain timeout");
        }

        for (Future<?> worker : workers) {
            worker.cancel(true);
        }

        executor.shutdownNow();

        log.info("EventBus stopped");
    }

    public void stop() {
        stop(5.0);
    }

    @Override
    public void close() {
        stop();
    }
}
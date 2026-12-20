package com.smartspace.backend.services;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartspace.backend.api.dto.AssistantDtos;
import com.smartspace.backend.api.dto.CommandDtos;
import com.smartspace.backend.api.dto.DeviceDtos;
import com.smartspace.backend.entities.CommandStatus;
import com.smartspace.backend.shared.auth.Permission;
import com.smartspace.backend.shared.auth.Principal;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;

import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

@Service
@ConditionalOnProperty(prefix = "smartspace.assistant", name = "enabled", havingValue = "true")
public class AssistantService {
    private static final int MAX_SESSIONS = 200;
    private static final int MAX_STEPS = 5;
    private static final int MAX_COMMANDS_PER_TURN = 3;
    private static final java.util.Set<String> ACCEPTED = java.util.Set.of("approved", "dispatched", "acknowledged", "awaiting_confirmation");
    private static final Map<String, Object> TOOL = Map.of(
            "type", "function",
            "function", Map.of(
                    "name", "execute_command",
                    "description", "Send a command to a device. Risky commands require human confirmation.",
                    "parameters", Map.of("type", "object", "properties", Map.of(
                            "slug", Map.of("type", "string"), "action", Map.of("type", "string"),
                            "parameters", Map.of("type", "object")), "required", List.of("slug", "action"))));

    private final DeviceService devices;
    private final CommandService commands;
    private final RestClient http;
    private final ObjectMapper json = new ObjectMapper();
    private final String model;
    private final String keepAlive;
    private final String language;
    private final double temperature;
    private final int numContext;
    private final int ackWaitSeconds;
    private final Map<SessionKey, List<Map<String, Object>>> sessions = new ConcurrentHashMap<>();

    public AssistantService(DeviceService devices, CommandService commands,
            @org.springframework.beans.factory.annotation.Value("${OLLAMA_URL:http://localhost:11434}") String baseUrl,
            @org.springframework.beans.factory.annotation.Value("${OLLAMA_MODEL:qwen2.5:7b}") String model,
            @org.springframework.beans.factory.annotation.Value("${OLLAMA_TIMEOUT:120}") long timeoutSeconds,
            @org.springframework.beans.factory.annotation.Value("${OLLAMA_KEEP_ALIVE:30m}") String keepAlive,
            @org.springframework.beans.factory.annotation.Value("${ASSISTANT_LANG:ru}") String language,
            @org.springframework.beans.factory.annotation.Value("${smartspace.assistant.temperature:0.1}") double temperature,
            @org.springframework.beans.factory.annotation.Value("${smartspace.assistant.num-ctx:4096}") int numContext,
            @org.springframework.beans.factory.annotation.Value("${smartspace.assistant.ack-wait:5}") int ackWaitSeconds) {
        this.devices = devices;
        this.commands = commands;
        this.model = model;
        this.keepAlive = keepAlive;
        this.language = language.equals("ru") ? "ru" : "en";
        this.temperature = temperature;
        this.numContext = numContext;
        this.ackWaitSeconds = ackWaitSeconds;
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(5));
        factory.setReadTimeout(Duration.ofSeconds(timeoutSeconds));
        this.http = RestClient.builder().baseUrl(baseUrl.replaceAll("/+$", "")).requestFactory(factory).build();
    }

    public AssistantDtos.Response respond(Principal actor, AssistantDtos.Request request) {
        actor.require(Permission.COMMAND_CREATE);
        SessionKey key = new SessionKey(actor.id(), request.sessionId());
        List<Map<String, Object>> history = session(key);
        List<Map<String, Object>> messages = new ArrayList<>();
        messages.add(Map.of("role", "system", "content", systemPrompt(actor)));
        messages.addAll(history);
        messages.add(Map.of("role", "user", "content", request.text().trim()));
        List<AssistantDtos.CommandExecution> executed = new ArrayList<>();
        int steps = 0;
        String finalText = "";
        for (steps = 1; steps <= MAX_STEPS; steps++) {
            Map<String, Object> message = chat(messages);
            messages.add(new LinkedHashMap<>(message));
            List<?> toolCalls = message.get("tool_calls") instanceof List<?> list ? list : List.of();
            if (toolCalls.isEmpty()) {
                finalText = message.get("content") instanceof String text ? text.trim() : "";
                break;
            }
            for (Object rawCall : toolCalls) {
                Map<String, Object> call = asMap(rawCall);
                Map<String, Object> function = asMap(call.get("function"));
                String name = String.valueOf(function.getOrDefault("name", ""));
                Map<String, Object> arguments = parseArguments(function.get("arguments"));
                AssistantDtos.CommandExecution execution = execute(actor, name, arguments, executed.size());
                if (execution != null) executed.add(execution);
                Map<String, Object> result = execution == null
                        ? Map.of("ok", false, "error", Map.of("code", "too_many_commands", "message", "Command limit reached for this turn"))
                        : Map.of("ok", execution.ok(), "status", execution.status(), "command_id", execution.commandId(), "reasons", execution.reasons());
                messages.add(Map.of("role", "tool", "tool_name", name, "content", writeJson(result)));
            }
        }
        if (steps > MAX_STEPS) steps = MAX_STEPS;
        if (finalText.isBlank()) finalText = fallback(executed);
        remember(key, history, request.text().trim(), finalText);
        List<String> pending = executed.stream().filter(c -> c.status().equals("awaiting_confirmation")).map(AssistantDtos.CommandExecution::commandId).toList();
        return new AssistantDtos.Response(finalText, executed, steps, request.sessionId(), pending);
    }

    public void reset(Principal actor, UUID sessionId) {
        actor.require(Permission.COMMAND_CREATE);
        sessions.remove(new SessionKey(actor.id(), sessionId));
    }

    private String systemPrompt(Principal actor) {
        String available;
        try {
            available = devices.list(actor, null, null, null, 60, 0).stream()
                    .map(d -> "- " + d.slug() + " | " + d.name() + " | " + d.type().value() + " | " + d.availability().value()
                            + " | " + String.join(",", d.capabilities()) + " | " + d.state())
                    .collect(java.util.stream.Collectors.joining("\n"));
        } catch (RuntimeException ex) { available = "(device list unavailable right now)"; }
        if (language.equals("ru")) return "Ты — голосовой ассистент умного дома Smart Space. Всегда вызывай инструменты для действий; не выдумывай результаты. Если команда вернула awaiting_confirmation, скажи, что её должен подтвердить человек; сам подтвердить её нельзя. Отвечай кратко на русском.\n\nДоступные устройства:\n" + (available.isBlank() ? "(нет)" : available);
        return "You are the Smart Space voice assistant. Control devices via tools; never fabricate results. A human must confirm awaiting_confirmation commands; you cannot. Reply concisely in English.\n\nAvailable devices:\n" + (available.isBlank() ? "(none)" : available);
    }

    private Map<String, Object> chat(List<Map<String, Object>> messages) {
        Map<String, Object> payload = Map.of("model", model, "messages", messages, "stream", false,
                "keep_alive", keepAlive, "options", Map.of("temperature", temperature, "num_ctx", numContext), "tools", List.of(TOOL));
        try {
            Map<?, ?> response = http.post().uri("/api/chat").body(payload).retrieve().body(Map.class);
            if (response == null || !(response.get("message") instanceof Map<?, ?> message)) throw new ApiException(org.springframework.http.HttpStatus.BAD_GATEWAY, "Ollama sent a malformed response");
            return stringMap(message);
        } catch (RestClientResponseException ex) {
            String body = ex.getResponseBodyAsString();
            String message = body.toLowerCase(java.util.Locale.ROOT);
            if (message.contains("does not support tools")) throw new ApiException(org.springframework.http.HttpStatus.SERVICE_UNAVAILABLE, "Ollama model does not support tool calling");
            if (ex.getStatusCode().value() == 404 || message.contains("not found")) throw new ApiException(org.springframework.http.HttpStatus.SERVICE_UNAVAILABLE, "Ollama model not found: " + model);
            throw new ApiException(org.springframework.http.HttpStatus.BAD_GATEWAY, "Ollama error " + ex.getStatusCode().value());
        } catch (ResourceAccessException ex) {
            if (ex.getCause() instanceof java.net.SocketTimeoutException) throw new ApiException(org.springframework.http.HttpStatus.GATEWAY_TIMEOUT, "Ollama did not answer in time");
            throw new ApiException(org.springframework.http.HttpStatus.SERVICE_UNAVAILABLE, "Cannot reach Ollama");
        }
    }

    private AssistantDtos.CommandExecution execute(Principal actor, String name, Map<String, Object> args, int count) {
        if (!name.equals("execute_command")) return new AssistantDtos.CommandExecution("", "", "", Map.of(), false, "error", List.of(), "unknown tool");
        if (count >= MAX_COMMANDS_PER_TURN) return null;
        Object rawSlug = args.get("slug"), rawAction = args.get("action"), rawParameters = args.getOrDefault("parameters", Map.of());
        if (!(rawSlug instanceof String slug) || !(rawAction instanceof String action) || !(rawParameters instanceof Map<?, ?> rawMap))
            return new AssistantDtos.CommandExecution("", String.valueOf(rawSlug), String.valueOf(rawAction), Map.of(), false, "error", List.of(), "invalid tool arguments");
        Map<String, Object> parameters = stringMap(rawMap);
        try {
            CommandDtos.Response command = commands.submit(actor, slug,
                    new CommandDtos.SubmitRequest(UUID.randomUUID(), action, parameters, CommandDtos.Source.AI), null);
            long deadline = System.nanoTime() + Duration.ofSeconds(ackWaitSeconds).toNanos();
            while ((command.status() == CommandStatus.APPROVED || command.status() == CommandStatus.DISPATCHED)
                    && System.nanoTime() < deadline) {
                try { Thread.sleep(250); } catch (InterruptedException ex) { Thread.currentThread().interrupt(); break; }
                command = commands.get(actor, command.commandId());
            }
            String status = command.status().getValue();
            return new AssistantDtos.CommandExecution(command.commandId().toString(), slug, action, parameters,
                    ACCEPTED.contains(status), status, command.decisionReasons(), null);
        } catch (RuntimeException ex) {
            return new AssistantDtos.CommandExecution("", slug, action, parameters, false, "error", List.of(), ex.getMessage());
        }
    }

    private synchronized List<Map<String, Object>> session(SessionKey key) {
        List<Map<String, Object>> value = sessions.remove(key);
        if (value == null) value = new ArrayList<>();
        sessions.put(key, value);
        while (sessions.size() > MAX_SESSIONS) sessions.remove(sessions.keySet().iterator().next());
        return value;
    }

    private void remember(SessionKey key, List<Map<String, Object>> history, String user, String assistant) {
        history.add(Map.of("role", "user", "content", user));
        history.add(Map.of("role", "assistant", "content", assistant));
        if (history.size() > 12) history.subList(0, history.size() - 12).clear();
        sessions.put(key, history);
    }

    private Map<String, Object> parseArguments(Object value) {
        if (value instanceof Map<?, ?> map) return stringMap(map);
        if (value instanceof String text) try { return json.readValue(text, new TypeReference<>() {}); }
        catch (Exception ignored) { return Map.of(); }
        return Map.of();
    }
    private Map<String, Object> asMap(Object value) { return value instanceof Map<?, ?> map ? stringMap(map) : Map.of(); }
    private Map<String, Object> stringMap(Map<?, ?> input) {
        Map<String, Object> output = new LinkedHashMap<>(); input.forEach((key, value) -> output.put(String.valueOf(key), value)); return output;
    }
    private String writeJson(Object value) { try { return json.writeValueAsString(value); } catch (Exception ex) { return "{}"; } }
    private String fallback(List<AssistantDtos.CommandExecution> results) {
        if (results.isEmpty()) return language.equals("ru") ? "Ничего не выполнено." : "Nothing executed.";
        long accepted = results.stream().filter(AssistantDtos.CommandExecution::ok).count();
        return language.equals("ru") ? "Выполнено команд: " + accepted + "." : "Executed " + accepted + " command(s).";
    }
    private record SessionKey(String userId, UUID sessionId) {}
}
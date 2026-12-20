package com.smartspace.backend.api;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataAccessException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.Map;

@RestController
@RequestMapping("/api/v1")
public class HealthController {
    private final JdbcTemplate jdbc;
    private final boolean assistantEnabled;
    public HealthController(JdbcTemplate jdbc, @Value("${smartspace.assistant.enabled:${ASSISTANT_ENABLED:false}}") boolean assistantEnabled) {
        this.jdbc = jdbc; this.assistantEnabled = assistantEnabled;
    }
    @GetMapping("/health")
    public Map<String, String> health() { return Map.of("status", "ok"); }
    @GetMapping("/ready")
    public Map<String, String> ready() {
        try { jdbc.queryForObject("SELECT 1", Integer.class); return Map.of("status", "ready"); }
        catch (DataAccessException ex) { throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "database unavailable"); }
    }
    @GetMapping("/features")
    public Map<String, Boolean> features() { return Map.of("assistant", assistantEnabled); }
}
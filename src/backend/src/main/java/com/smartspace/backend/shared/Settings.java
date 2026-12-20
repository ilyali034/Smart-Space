package backend.src.main.java.com.smartspace.backend.shared;

import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.stream.Collectors;

public record Settings(
        String databaseUrl,
        boolean dbEcho,
        int dbPoolSize,
        int dbMaxOverflow,

        String mqttHost,
        int mqttPort,
        String mqttUsername,
        String mqttPassword,
        String mqttTopicPrefix,
        boolean mqttTls,
        int mqttKeepalive,

        String environment,
        String logLevel,
        boolean logJson,
        List<String> corsOrigins,

        double maintenanceInterval,
        int ackTimeout,
        int commandRateLimit,

        boolean assistantEnabled,
        String ollamaUrl,
        String ollamaModel,
        double ollamaTimeout,
        String ollamaKeepAlive,
        String assistantLanguage
) {

    private static final Set<String> TRUE_VALUES =
            Set.of("1", "true", "yes", "on");

    public Settings {
        corsOrigins = List.copyOf(corsOrigins);
    }

    // --------------------------------------------------
    // Environment helpers
    // --------------------------------------------------

    private static String env(String name, String defaultValue) {
        String value = System.getenv(name);
        return value != null ? value : defaultValue;
    }

    private static boolean bool(String name, boolean defaultValue) {
        String value = env(name, String.valueOf(defaultValue));

        return TRUE_VALUES.contains(
                value.trim().toLowerCase(Locale.ROOT)
        );
    }

    private static int integer(String name, int defaultValue) {
        return Integer.parseInt(
                env(name, String.valueOf(defaultValue)).trim()
        );
    }

    private static double decimal(String name, double defaultValue) {
        return Double.parseDouble(
                env(name, String.valueOf(defaultValue)).trim()
        );
    }

    private static String optionalEnv(String name) {
        String value = System.getenv(name);

        if (value == null || value.isBlank()) {
            return null;
        }

        return value;
    }

    // --------------------------------------------------
    // Environment
    // --------------------------------------------------

    public static Settings fromEnv() {

        String databaseUrl = System.getenv("DATABASE_URL");

        if (databaseUrl == null || databaseUrl.isBlank()) {
            throw new IllegalStateException(
                    "DATABASE_URL is not set"
            );
        }

        List<String> corsOrigins = Arrays.stream(
                        env("CORS_ORIGINS", "").split(",")
                )
                .map(String::trim)
                .filter(origin -> !origin.isEmpty())
                .collect(Collectors.toList());

        return new Settings(

                // Database
                databaseUrl,
                bool("DB_ECHO", false),
                integer("DB_POOL_SIZE", 10),
                integer("DB_MAX_OVERFLOW", 20),

                // MQTT
                env("MQTT_HOST", "localhost"),
                integer("MQTT_PORT", 1883),
                optionalEnv("MQTT_USERNAME"),
                optionalEnv("MQTT_PASSWORD"),
                env("MQTT_TOPIC_PREFIX",
                        "smart-space/devices").replaceAll("^/+|/+$", ""),
                bool("MQTT_TLS", false),
                integer("MQTT_KEEPALIVE", 30),

                // Production
                env("APP_ENV", "development")
                        .trim()
                        .toLowerCase(Locale.ROOT),

                env("LOG_LEVEL", "INFO")
                        .toUpperCase(Locale.ROOT),

                bool("LOG_JSON", false),
                corsOrigins,

                decimal("MAINTENANCE_INTERVAL", 5.0),
                integer("ACK_TIMEOUT_SECONDS", 60),
                integer("COMMAND_RATE_LIMIT", 100),

                // AI Assistant
                bool("ASSISTANT_ENABLED", false),
                env("OLLAMA_URL", "http://localhost:11434")
                        .replaceAll("/+$", ""),
                env("OLLAMA_MODEL", "qwen2.5:7b"),
                decimal("OLLAMA_TIMEOUT", 120.0),
                env("OLLAMA_KEEP_ALIVE", "30m"),
                env("ASSISTANT_LANG", "ru")
        );
    }

    // --------------------------------------------------
    // Environment checks
    // --------------------------------------------------

    public boolean isProduction() {
        return environment.equals("production");
    }

    // --------------------------------------------------
    // Production validation
    // --------------------------------------------------

    public void validateForProduction() {

        if (!isProduction()) {
            return;
        }

        List<String> problems = new java.util.ArrayList<>();

        if (databaseUrl.contains("change_me")
                || databaseUrl.contains(":password@")) {

            problems.add(
                    "DATABASE_URL contains a placeholder password"
            );
        }

        boolean localBroker = Set.of(
                "localhost",
                "127.0.0.1"
        ).contains(mqttHost);

        if (!localBroker
                && (mqttUsername == null || mqttPassword == null)) {

            problems.add(
                    "MQTT_USERNAME/MQTT_PASSWORD are required for a remote broker"
            );
        }

        if (!problems.isEmpty()) {
            throw new IllegalStateException(
                    "unsafe production configuration: "
                            + String.join("; ", problems)
            );
        }
    }
}

package com.smartspace.backend.services;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartspace.backend.entities.CommandEntity;
import org.eclipse.paho.client.mqttv3.MqttClient;
import org.eclipse.paho.client.mqttv3.MqttConnectOptions;
import org.eclipse.paho.client.mqttv3.MqttMessage;
import org.eclipse.paho.client.mqttv3.persist.MemoryPersistence;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

@Component
public class MqttCommandDispatcher {
    private final String host;
    private final int port;
    private final String username;
    private final String password;
    private final String topicPrefix;
    private final boolean tls;
    private final int keepalive;
    private final ObjectMapper mapper = new ObjectMapper();

    public MqttCommandDispatcher(@Value("${smartspace.mqtt.host:localhost}") String host,
            @Value("${smartspace.mqtt.port:1883}") int port,
            @Value("${smartspace.mqtt.username:}") String username,
            @Value("${smartspace.mqtt.password:}") String password,
            @Value("${smartspace.mqtt.topic-prefix:smart-space/devices}") String topicPrefix,
            @Value("${smartspace.mqtt.tls:false}") boolean tls,
            @Value("${smartspace.mqtt.keepalive:30}") int keepalive) {
        this.host = host; this.port = port; this.username = username; this.password = password;
        this.topicPrefix = topicPrefix.replaceAll("^/+|/+$", ""); this.tls = tls; this.keepalive = keepalive;
    }

    public void dispatch(CommandEntity command) throws Exception {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("command_id", command.getCommandId().toString());
        payload.put("device_id", command.getDeviceId().toString());
        payload.put("action", command.getAction());
        payload.put("parameters", command.getParameters());
        payload.put("correlation_id", command.getCorrelationId() == null ? null : command.getCorrelationId().toString());
        String broker = (tls ? "ssl" : "tcp") + "://" + host + ":" + port;
        String clientId = "smart-space-backend-" + UUID.randomUUID();
        try (MqttClient client = new MqttClient(broker, clientId, new MemoryPersistence())) {
            MqttConnectOptions options = new MqttConnectOptions();
            options.setCleanSession(true);
            options.setKeepAliveInterval(keepalive);
            if (!username.isBlank()) options.setUserName(username);
            if (!password.isBlank()) options.setPassword(password.toCharArray());
            client.connect(options);
            MqttMessage message = new MqttMessage(mapper.writeValueAsBytes(payload));
            message.setQos(1);
            message.setRetained(false);
            client.publish(topicPrefix + "/" + command.getDeviceId() + "/commands", message);
            client.disconnect();
        }
    }
}
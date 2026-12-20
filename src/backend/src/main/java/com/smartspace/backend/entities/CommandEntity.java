package com.smartspace.backend.entities;

import jakarta.persistence.*;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.UpdateTimestamp;
import org.hibernate.type.SqlTypes;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Entity
@Table(
    name = "command",
    uniqueConstraints = {
        @UniqueConstraint(name = "uq_command_command_id", columnNames = "command_id")
    },
    indexes = {
        @Index(name = "ix_command_device_created", columnList = "device_id, created_at"),
        @Index(name = "ix_command_status", columnList = "status")
    }
)
public class CommandEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(updatable = false, nullable = false)
    private UUID id;

    @Column(name = "command_id", nullable = false)
    private UUID commandId;

    @Column(name = "device_id", nullable = false)
    private UUID deviceId;

    @Column(length = 64, nullable = false)
    private String action;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb", nullable = false)
    private Map<String, Object> parameters = new HashMap<>();

    @Column(length = 32, nullable = false)
    private CommandStatus status = CommandStatus.PENDING;

    @Column(length = 16, nullable = false)
    private String source;

    @Column(name = "requested_by", length = 64, nullable = false)
    private String requestedBy;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "decision_reasons", columnDefinition = "jsonb", nullable = false)
    private List<String> decisionReasons = new ArrayList<>();

    @Column(name = "correlation_id")
    private UUID correlationId;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false, columnDefinition = "TIMESTAMP WITH TIME ZONE")
    private OffsetDateTime createdAt;

    @UpdateTimestamp
    @Column(name = "updated_at", nullable = false, columnDefinition = "TIMESTAMP WITH TIME ZONE")
    private OffsetDateTime updatedAt;

    @Column(name = "expires_at", columnDefinition = "TIMESTAMP WITH TIME ZONE")
    private OffsetDateTime expiresAt;

    @Column(name = "dispatched_at", columnDefinition = "TIMESTAMP WITH TIME ZONE")
    private OffsetDateTime dispatchedAt;

    @Column(name = "acked_at", columnDefinition = "TIMESTAMP WITH TIME ZONE")
    private OffsetDateTime ackedAt;

    public CommandEntity() {
    }

    public void transitionStatus(CommandStatus newStatus) {
        if (this.status.isTerminal()) {
            throw new InvalidStatusTransitionException(this.status.getValue() + " is terminal");
        }
        if (!this.status.canTransitionTo(newStatus)) {
            throw new InvalidStatusTransitionException(
                "invalid transition: " + this.status.getValue() + " -> " + newStatus.getValue()
            );
        }
        this.status = newStatus;
        this.updatedAt = OffsetDateTime.now();
    }

    public UUID getId() {
        return id;
    }

    public void setId(UUID id) {
        this.id = id;
    }

    public UUID getCommandId() {
        return commandId;
    }

    public void setCommandId(UUID commandId) {
        this.commandId = commandId;
    }

    public UUID getDeviceId() {
        return deviceId;
    }

    public void setDeviceId(UUID deviceId) {
        this.deviceId = deviceId;
    }

    public String getAction() {
        return action;
    }

    public void setAction(String action) {
        this.action = action;
    }

    public Map<String, Object> getParameters() {
        return parameters;
    }

    public void setParameters(Map<String, Object> parameters) {
        this.parameters = parameters;
    }

    public CommandStatus getStatus() {
        return status;
    }

    public void setStatus(CommandStatus status) {
        this.status = status;
    }

    public String getSource() {
        return source;
    }

    public void setSource(String source) {
        this.source = source;
    }

    public String getRequestedBy() {
        return requestedBy;
    }

    public void setRequestedBy(String requestedBy) {
        this.requestedBy = requestedBy;
    }

    public List<String> getDecisionReasons() {
        return decisionReasons;
    }

    public void setDecisionReasons(List<String> decisionReasons) {
        this.decisionReasons = decisionReasons;
    }

    public UUID getCorrelationId() {
        return correlationId;
    }

    public void setCorrelationId(UUID correlationId) {
        this.correlationId = correlationId;
    }

    public OffsetDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(OffsetDateTime createdAt) {
        this.createdAt = createdAt;
    }

    public OffsetDateTime getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(OffsetDateTime updatedAt) {
        this.updatedAt = updatedAt;
    }

    public OffsetDateTime getExpiresAt() {
        return expiresAt;
    }

    public void setExpiresAt(OffsetDateTime expiresAt) {
        this.expiresAt = expiresAt;
    }

    public OffsetDateTime getDispatchedAt() {
        return dispatchedAt;
    }

    public void setDispatchedAt(OffsetDateTime dispatchedAt) {
        this.dispatchedAt = dispatchedAt;
    }

    public OffsetDateTime getAckedAt() {
        return ackedAt;
    }

    public void setAckedAt(OffsetDateTime ackedAt) {
        this.ackedAt = ackedAt;
    }
}

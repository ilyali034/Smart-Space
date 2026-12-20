package com.smartspace.backend.entities;

import jakarta.persistence.*;
import org.hibernate.annotations.ColumnDefault;
import org.hibernate.annotations.UpdateTimestamp;

import java.time.OffsetDateTime;

@Entity
@Table(name = "system_state")
public class SystemStateEntity {

    @Id
    @Column(length = 32, nullable = false)
    private String id;

    @Column(name = "emergency_stop", nullable = false)
    @ColumnDefault("false")
    private Boolean emergencyStop = false;

    @UpdateTimestamp
    @Column(name = "updated_at", nullable = false, columnDefinition = "TIMESTAMP WITH TIME ZONE")
    private OffsetDateTime updatedAt;

    public SystemStateEntity() {
    }

    public String getId() {
        return id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public Boolean getEmergencyStop() {
        return emergencyStop;
    }

    public void setEmergencyStop(Boolean emergencyStop) {
        this.emergencyStop = emergencyStop;
    }

    public OffsetDateTime getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(OffsetDateTime updatedAt) {
        this.updatedAt = updatedAt;
    }
}

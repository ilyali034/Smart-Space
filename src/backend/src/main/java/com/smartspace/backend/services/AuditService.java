package com.smartspace.backend.services;

import com.smartspace.backend.api.dto.AuditDtos;
import com.smartspace.backend.entities.AuditLogEntity;
import com.smartspace.backend.repositories.AuditLogRepository;
import com.smartspace.backend.shared.OffsetPageRequest;
import com.smartspace.backend.shared.auth.Permission;
import com.smartspace.backend.shared.auth.Principal;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.HashMap;
import java.util.UUID;

@Service
public class AuditService {
    private final AuditLogRepository audit;
    public AuditService(AuditLogRepository audit) { this.audit = audit; }

    public void record(String actor, String action, String target, UUID correlationId, Map<String, Object> details) {
        AuditLogEntity entry = new AuditLogEntity();
        entry.setActor(actor);
        entry.setAction(action);
        entry.setTarget(target);
        entry.setCorrelationId(correlationId);
        entry.setDetails(details == null ? Map.of() : new HashMap<>(details));
        audit.save(entry);
    }

    @Transactional(readOnly = true)
    public List<AuditDtos.Entry> entries(Principal actor, String action, String target, int limit, int offset) {
        actor.require(Permission.AUDIT_READ);
        return audit.findFiltered(action, target, null, OffsetPageRequest.of(limit, offset)).stream().map(this::toEntry).toList();
    }

    @Transactional(readOnly = true)
    public List<AuditDtos.Activity> activities(Principal actor, String action, String target, String kind, int limit, int offset) {
        actor.require(Permission.AUDIT_READ);
        return audit.findFiltered(action, target, kind, OffsetPageRequest.of(limit, offset)).stream().map(row -> {
            Object status = row.getDetails().get("status");
            String summary = status == null ? row.getAction() + " on " + row.getTarget() : row.getAction() + ": " + status;
            return new AuditDtos.Activity(row.getId(), row.getOccurredAt(), row.getAction().split("\\.", 2)[0],
                    row.getAction(), row.getActor(), row.getTarget(), summary, row.getCorrelationId(), row.getDetails());
        }).toList();
    }

    private AuditDtos.Entry toEntry(AuditLogEntity row) {
        return new AuditDtos.Entry(row.getId(), row.getOccurredAt(), row.getActor(), row.getAction(), row.getTarget(), row.getCorrelationId(), row.getDetails());
    }
}
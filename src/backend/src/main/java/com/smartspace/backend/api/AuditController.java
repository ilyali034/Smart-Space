package com.smartspace.backend.api;

import com.smartspace.backend.api.dto.AuditDtos;
import com.smartspace.backend.services.AuditService;
import com.smartspace.backend.shared.auth.Principal;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@Validated
@RequestMapping("/api/v1")
public class AuditController {
    private final AuditService audit;
    public AuditController(AuditService audit) { this.audit = audit; }

    @GetMapping("/audit")
    public List<AuditDtos.Entry> list(@AuthenticationPrincipal Principal actor,
            @RequestParam(required = false) String action, @RequestParam(required = false) String target,
            @RequestParam(defaultValue = "100") @Min(1) @Max(500) int limit,
            @RequestParam(defaultValue = "0") @Min(0) int offset) {
        return audit.entries(actor, action, target, limit, offset);
    }

    @GetMapping("/activities")
    public List<AuditDtos.Activity> activities(@AuthenticationPrincipal Principal actor,
            @RequestParam(required = false) String action, @RequestParam(required = false) String target,
            @RequestParam(required = false) String kind,
            @RequestParam(defaultValue = "100") @Min(1) @Max(500) int limit,
            @RequestParam(defaultValue = "0") @Min(0) int offset) {
        return audit.activities(actor, action, target, kind, limit, offset);
    }
}
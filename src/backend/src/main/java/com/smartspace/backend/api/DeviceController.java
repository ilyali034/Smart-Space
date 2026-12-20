package com.smartspace.backend.api;

import com.smartspace.backend.api.dto.DeviceDtos;
import com.smartspace.backend.services.DeviceService;
import com.smartspace.backend.shared.auth.Principal;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.validation.annotation.Validated;
import org.springframework.http.HttpStatus;

import java.util.List;
import java.util.UUID;

@RestController
@Validated
@RequestMapping("/api/v1/devices")
public class DeviceController {
    private final DeviceService devices;
    public DeviceController(DeviceService devices) { this.devices = devices; }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public DeviceDtos.Response create(@AuthenticationPrincipal Principal actor,
                                     @Valid @RequestBody DeviceDtos.CreateRequest request,
                                     @RequestHeader(value = "X-Correlation-ID", required = false) UUID correlationId) {
        return devices.create(actor, request, correlationId);
    }

    @GetMapping
    public List<DeviceDtos.Response> list(@AuthenticationPrincipal Principal actor,
            @RequestParam(required = false) UUID roomId,
            @RequestParam(required = false) String type,
            @RequestParam(required = false) String availability,
            @RequestParam(defaultValue = "100") @Min(1) @Max(500) int limit,
            @RequestParam(defaultValue = "0") @Min(0) int offset) {
        return devices.list(actor, roomId, type, availability, limit, offset);
    }

    @GetMapping("/{deviceId}")
    public DeviceDtos.Response get(@AuthenticationPrincipal Principal actor, @PathVariable UUID deviceId) {
        return devices.get(actor, deviceId);
    }

    @DeleteMapping("/{deviceId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@AuthenticationPrincipal Principal actor, @PathVariable UUID deviceId,
                       @RequestHeader(value = "X-Correlation-ID", required = false) UUID correlationId) {
        devices.delete(actor, deviceId, correlationId);
    }

    @PutMapping("/{slug}/availability")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void reportAvailability(@AuthenticationPrincipal Principal actor, @PathVariable String slug,
                                   @Valid @RequestBody DeviceDtos.AvailabilityRequest request) {
        devices.reportAvailability(actor, slug, request.availability(), request.seenAt());
    }

    @PutMapping("/{slug}/state")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void reportState(@AuthenticationPrincipal Principal actor, @PathVariable String slug,
                            @Valid @RequestBody DeviceDtos.StateRequest request) {
        devices.reportState(actor, slug, request);
    }
}
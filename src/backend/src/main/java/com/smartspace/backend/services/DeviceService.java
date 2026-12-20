package com.smartspace.backend.services;

import com.smartspace.backend.api.dto.DeviceDtos;
import com.smartspace.backend.entities.DeviceEntity;
import com.smartspace.backend.entities.RoomEntity;
import com.smartspace.backend.repositories.DeviceRepository;
import com.smartspace.backend.repositories.RoomRepository;
import com.smartspace.backend.shared.OffsetPageRequest;
import com.smartspace.backend.shared.auth.Permission;
import com.smartspace.backend.shared.auth.Principal;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class DeviceService {
    private final DeviceRepository devices;
    private final RoomRepository rooms;
    private final AuditService audit;

    public DeviceService(DeviceRepository devices, RoomRepository rooms, AuditService audit) {
        this.devices = devices;
        this.rooms = rooms;
        this.audit = audit;
    }

    @Transactional
    public DeviceDtos.Response create(Principal actor, DeviceDtos.CreateRequest request, UUID correlationId) {
        actor.require(Permission.DEVICE_WRITE);
        DeviceEntity device = new DeviceEntity();
        device.setSlug(request.slug());
        device.setName(request.name().trim());
        device.setType(request.type().value());
        device.setCapabilities(request.capabilities() == null ? new ArrayList<>() : new ArrayList<>(request.capabilities()));
        if (request.roomId() != null) {
            RoomEntity room = rooms.findById(request.roomId()).orElseThrow(() -> ApiException.notFound("room not found: " + request.roomId()));
            device.setRoom(room);
        }
        try {
            DeviceEntity saved = devices.saveAndFlush(device);
                Map<String, Object> details = new HashMap<>();
                details.put("slug", saved.getSlug());
                details.put("type", request.type().value());
                details.put("room_id", request.roomId());
                audit.record(actor.id(), "device.create", saved.getId().toString(), correlationId, details);
            return toResponse(saved);
        } catch (org.springframework.dao.DataIntegrityViolationException ex) {
            throw ApiException.conflict("device slug already exists: " + request.slug());
        }
    }

    @Transactional(readOnly = true)
    public DeviceDtos.Response get(Principal actor, UUID id) {
        actor.require(Permission.DEVICE_READ);
        return devices.findById(id).map(this::toResponse).orElseThrow(() -> ApiException.notFound("device not found: " + id));
    }

    @Transactional(readOnly = true)
    public List<DeviceDtos.Response> list(Principal actor, UUID roomId, String type, String availability, int limit, int offset) {
        actor.require(Permission.DEVICE_READ);
        var typeFilter = type == null ? null : DeviceDtos.DeviceType.fromValue(type).value();
        var availabilityFilter = availability == null ? null : DeviceDtos.Availability.fromValue(availability).value();
        return devices.findFiltered(roomId, typeFilter, availabilityFilter, OffsetPageRequest.of(limit, offset))
                .stream().map(this::toResponse).toList();
    }

    @Transactional
    public void delete(Principal actor, UUID id, UUID correlationId) {
        actor.require(Permission.DEVICE_DELETE);
        DeviceEntity device = devices.findById(id).orElseThrow(() -> ApiException.notFound("device not found: " + id));
        String slug = device.getSlug();
        devices.delete(device);
        audit.record(actor.id(), "device.delete", id.toString(), correlationId, Map.of("slug", slug));
    }

    @Transactional
    public void reportAvailability(Principal actor, String slug, DeviceDtos.Availability availability, OffsetDateTime seenAt) {
        actor.require(Permission.DEVICE_REPORT);
        DeviceEntity device = devices.findBySlugForUpdate(slug).orElseThrow(() -> ApiException.notFound("device not found: " + slug));
        if (seenAt != null) device.setLastSeenAt(seenAt);
        device.setAvailability(availability.value());
    }

    @Transactional
    public void reportState(Principal actor, String slug, DeviceDtos.StateRequest request) {
        actor.require(Permission.DEVICE_REPORT);
        DeviceEntity device = devices.findBySlugForUpdate(slug).orElseThrow(() -> ApiException.notFound("device not found: " + slug));
        if (!Boolean.TRUE.equals(device.getEnabled())) throw ApiException.conflict("device is disabled: " + slug);
        Map<String, Object> merged = new HashMap<>(device.getState());
        merged.putAll(request.state());
        device.setState(merged);
        device.setLastSeenAt(request.seenAt() == null ? OffsetDateTime.now() : request.seenAt());
        device.setAvailability(DeviceDtos.Availability.ONLINE.value());
    }

    public DeviceDtos.Response toResponse(DeviceEntity device) {
        return new DeviceDtos.Response(device.getId(), device.getSlug(), device.getName(),
                DeviceDtos.DeviceType.fromValue(device.getType()), device.getRoom() == null ? null : device.getRoom().getId(),
                device.getEnabled(), DeviceDtos.Availability.fromValue(device.getAvailability()),
                List.copyOf(device.getCapabilities()), Collections.unmodifiableMap(new HashMap<>(device.getState())),
                device.getFirmwareVersion(), device.getLastSeenAt());
    }
}
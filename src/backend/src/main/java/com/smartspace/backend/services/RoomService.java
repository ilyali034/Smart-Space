package com.smartspace.backend.services;

import com.smartspace.backend.api.dto.RoomDtos;
import com.smartspace.backend.entities.RoomEntity;
import com.smartspace.backend.repositories.RoomRepository;
import com.smartspace.backend.shared.OffsetPageRequest;
import com.smartspace.backend.shared.auth.Permission;
import com.smartspace.backend.shared.auth.Principal;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class RoomService {
    private final RoomRepository rooms;
    private final AuditService audit;
    public RoomService(RoomRepository rooms, AuditService audit) { this.rooms = rooms; this.audit = audit; }

    @Transactional
    public RoomDtos.Response create(Principal actor, RoomDtos.CreateRequest request, UUID correlationId) {
        actor.require(Permission.ROOM_WRITE);
        RoomEntity room = new RoomEntity();
        room.setSlug(request.slug());
        room.setName(request.name().trim());
        try {
            RoomEntity saved = rooms.saveAndFlush(room);
            audit.record(actor.id(), "room.create", saved.getId().toString(), correlationId,
                    Map.of("slug", saved.getSlug(), "name", saved.getName()));
            return toResponse(saved);
        } catch (org.springframework.dao.DataIntegrityViolationException ex) {
            throw ApiException.conflict("room slug already exists: " + request.slug());
        }
    }

    @Transactional(readOnly = true)
    public RoomDtos.Response get(Principal actor, UUID id) {
        actor.require(Permission.ROOM_READ);
        return rooms.findById(id).map(this::toResponse).orElseThrow(() -> ApiException.notFound("room not found: " + id));
    }

    @Transactional(readOnly = true)
    public List<RoomDtos.Response> list(Principal actor, int limit, int offset) {
        actor.require(Permission.ROOM_READ);
        return rooms.findAllByOrderBySlugAsc(OffsetPageRequest.of(limit, offset)).stream().map(this::toResponse).toList();
    }

    @Transactional
    public RoomDtos.Response update(Principal actor, UUID id, RoomDtos.UpdateRequest request, UUID correlationId) {
        actor.require(Permission.ROOM_WRITE);
        RoomEntity room = rooms.findByIdForUpdate(id).orElseThrow(() -> ApiException.notFound("room not found: " + id));
        room.setName(request.name().trim());
        audit.record(actor.id(), "room.update", id.toString(), correlationId, Map.of("name", room.getName()));
        return toResponse(room);
    }

    @Transactional
    public void delete(Principal actor, UUID id, UUID correlationId) {
        actor.require(Permission.ROOM_DELETE);
        RoomEntity room = rooms.findByIdForUpdate(id).orElseThrow(() -> ApiException.notFound("room not found: " + id));
        String slug = room.getSlug();
        rooms.delete(room);
        audit.record(actor.id(), "room.delete", id.toString(), correlationId, Map.of("slug", slug));
    }

    private RoomDtos.Response toResponse(RoomEntity room) {
        return new RoomDtos.Response(room.getId(), room.getSlug(), room.getName(), room.getCreatedAt(), room.getUpdatedAt());
    }
}
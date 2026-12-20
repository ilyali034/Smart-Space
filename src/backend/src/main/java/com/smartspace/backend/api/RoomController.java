package com.smartspace.backend.api;

import com.smartspace.backend.api.dto.RoomDtos;
import com.smartspace.backend.services.RoomService;
import com.smartspace.backend.shared.auth.Principal;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@Validated
@RequestMapping("/api/v1/rooms")
public class RoomController {
    private final RoomService rooms;
    public RoomController(RoomService rooms) { this.rooms = rooms; }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public RoomDtos.Response create(@AuthenticationPrincipal Principal actor, @Valid @RequestBody RoomDtos.CreateRequest request,
                                    @RequestHeader(value = "X-Correlation-ID", required = false) UUID correlationId) {
        return rooms.create(actor, request, correlationId);
    }

    @GetMapping
    public List<RoomDtos.Response> list(@AuthenticationPrincipal Principal actor,
            @RequestParam(defaultValue = "100") @Min(1) @Max(500) int limit,
            @RequestParam(defaultValue = "0") @Min(0) int offset) { return rooms.list(actor, limit, offset); }

    @GetMapping("/{roomId}")
    public RoomDtos.Response get(@AuthenticationPrincipal Principal actor, @PathVariable UUID roomId) { return rooms.get(actor, roomId); }

    @PutMapping("/{roomId}")
    public RoomDtos.Response update(@AuthenticationPrincipal Principal actor, @PathVariable UUID roomId,
            @Valid @RequestBody RoomDtos.UpdateRequest request,
            @RequestHeader(value = "X-Correlation-ID", required = false) UUID correlationId) {
        return rooms.update(actor, roomId, request, correlationId);
    }

    @DeleteMapping("/{roomId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@AuthenticationPrincipal Principal actor, @PathVariable UUID roomId,
            @RequestHeader(value = "X-Correlation-ID", required = false) UUID correlationId) { rooms.delete(actor, roomId, correlationId); }
}
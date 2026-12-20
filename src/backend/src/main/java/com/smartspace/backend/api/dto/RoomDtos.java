package com.smartspace.backend.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.OffsetDateTime;
import java.util.UUID;

public final class RoomDtos {
    private RoomDtos() {}
    public record CreateRequest(@NotBlank @Pattern(regexp = "^[a-z0-9_]{3,64}$") String slug,
                                @NotBlank @Size(max = 100) String name) {}
    public record UpdateRequest(@NotBlank @Size(max = 100) String name) {}
    public record Response(UUID id, String slug, String name, OffsetDateTime createdAt, OffsetDateTime updatedAt) {}
}
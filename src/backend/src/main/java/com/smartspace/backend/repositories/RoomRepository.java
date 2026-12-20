package com.smartspace.backend.repositories;

import com.smartspace.backend.entities.RoomEntity;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** Persistence operations for rooms. */
public interface RoomRepository extends JpaRepository<RoomEntity, UUID> {

    Optional<RoomEntity> findBySlug(String slug);

    boolean existsBySlug(String slug);

    List<RoomEntity> findAllByOrderBySlugAsc(Pageable pageable);
}
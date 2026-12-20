package com.smartspace.backend.repositories;

import com.smartspace.backend.entities.RoomEntity;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** Persistence operations for rooms. */
public interface RoomRepository extends JpaRepository<RoomEntity, UUID> {

    Optional<RoomEntity> findBySlug(String slug);

    boolean existsBySlug(String slug);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select r from RoomEntity r where r.id = :id")
    Optional<RoomEntity> findByIdForUpdate(@Param("id") UUID id);

    List<RoomEntity> findAllByOrderBySlugAsc(Pageable pageable);
}
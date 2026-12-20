package com.smartspace.backend.repositories;

import com.smartspace.backend.entities.DeviceEntity;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** Persistence operations for registered devices. */
public interface DeviceRepository extends JpaRepository<DeviceEntity, UUID> {

    Optional<DeviceEntity> findBySlug(String slug);

    boolean existsBySlug(String slug);

        @Lock(LockModeType.PESSIMISTIC_WRITE)
        @Query("select d from DeviceEntity d where d.slug = :slug")
        Optional<DeviceEntity> findBySlugForUpdate(@Param("slug") String slug);

    @Query("""
            select d from DeviceEntity d
            where (:roomId is null or d.room.id = :roomId)
              and (:type is null or d.type = :type)
              and (:availability is null or d.availability = :availability)
            order by d.slug asc
            """)
    List<DeviceEntity> findFiltered(
            @Param("roomId") UUID roomId,
            @Param("type") String type,
            @Param("availability") String availability,
            Pageable pageable);
}
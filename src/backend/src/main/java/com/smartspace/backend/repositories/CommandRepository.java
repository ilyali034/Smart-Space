package com.smartspace.backend.repositories;

import com.smartspace.backend.entities.CommandEntity;
import com.smartspace.backend.entities.CommandStatus;
import jakarta.persistence.LockModeType;
import jakarta.persistence.QueryHint;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.data.jpa.repository.QueryHints;

import java.time.OffsetDateTime;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** Persistence operations for commands and their lifecycle maintenance. */
public interface CommandRepository extends JpaRepository<CommandEntity, UUID> {

    /** Finds the externally supplied idempotency key (not the database primary key). */
    Optional<CommandEntity> findByCommandId(UUID commandId);

    boolean existsByCommandId(UUID commandId);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from CommandEntity c where c.commandId = :commandId")
    Optional<CommandEntity> findByCommandIdForUpdate(@Param("commandId") UUID commandId);

    @Query("""
            select c from CommandEntity c
            where (:status is null or c.status = :status)
              and (:deviceId is null or c.deviceId = :deviceId)
            order by c.createdAt desc
            """)
    List<CommandEntity> findFiltered(
            @Param("status") CommandStatus status,
            @Param("deviceId") UUID deviceId,
            Pageable pageable);

    long countByDeviceIdAndCreatedAtGreaterThanEqual(UUID deviceId, OffsetDateTime since);

    List<CommandEntity> findByDeviceIdAndActionAndStatusIn(
            UUID deviceId,
            String action,
            Collection<CommandStatus> statuses);

    List<CommandEntity> findByStatusAndUpdatedAtBefore(
            CommandStatus status,
            OffsetDateTime updatedBefore);

    List<CommandEntity> findByStatusAndDispatchedAtBefore(
            CommandStatus status,
            OffsetDateTime dispatchedBefore);

    List<CommandEntity> findByStatusOrderByCreatedAtAsc(CommandStatus status, Pageable pageable);

    List<CommandEntity> findByStatusAndUpdatedAtBeforeOrderByUpdatedAtAsc(
            CommandStatus status, OffsetDateTime updatedBefore, Pageable pageable);

    /** Claims pending confirmations without waiting for rows claimed by another worker. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from CommandEntity c where c.status = :status order by c.createdAt asc")
    @QueryHints(@QueryHint(name = "jakarta.persistence.lock.timeout", value = "-2"))
    List<CommandEntity> claimByStatusForUpdateSkipLocked(
            @Param("status") CommandStatus status,
            Pageable pageable);

    /** Claims dispatched commands older than the cutoff for timeout processing. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("""
            select c from CommandEntity c
            where c.status = :status and c.dispatchedAt < :cutoff
            order by c.dispatchedAt asc
            """)
    @QueryHints(@QueryHint(name = "jakarta.persistence.lock.timeout", value = "-2"))
    List<CommandEntity> claimDispatchedBeforeForUpdateSkipLocked(
            @Param("status") CommandStatus status,
            @Param("cutoff") OffsetDateTime cutoff,
            Pageable pageable);
}
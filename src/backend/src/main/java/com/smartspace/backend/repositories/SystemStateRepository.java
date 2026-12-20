package com.smartspace.backend.repositories;

import com.smartspace.backend.entities.SystemStateEntity;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/** Persistence operations for global safety state. */
public interface SystemStateRepository extends JpaRepository<SystemStateEntity, String> {

    String GLOBAL_STATE_ID = "global";

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select s from SystemStateEntity s where s.id = :id")
    java.util.Optional<SystemStateEntity> findByIdForUpdate(@Param("id") String id);
}
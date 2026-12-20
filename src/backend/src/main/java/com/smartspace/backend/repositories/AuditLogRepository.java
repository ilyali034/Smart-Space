package com.smartspace.backend.repositories;

import com.smartspace.backend.entities.AuditLogEntity;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.UUID;

public interface AuditLogRepository extends JpaRepository<AuditLogEntity, UUID> {
        @Query("""
                        select a from AuditLogEntity a
                        where (:action is null or a.action = :action)
                            and (:target is null or a.target = :target)
                            and (:kind is null or a.action like concat(:kind, '.%'))
                        order by a.occurredAt desc
                        """)
        List<AuditLogEntity> findFiltered(@Param("action") String action,
                                                                            @Param("target") String target,
                                                                            @Param("kind") String kind,
                                                                            Pageable pageable);

    List<AuditLogEntity> findByActionAndTargetOrderByOccurredAtDesc(String action, String target, Pageable pageable);
    List<AuditLogEntity> findByActionOrderByOccurredAtDesc(String action, Pageable pageable);
    List<AuditLogEntity> findByTargetOrderByOccurredAtDesc(String target, Pageable pageable);
    List<AuditLogEntity> findAllByOrderByOccurredAtDesc(Pageable pageable);
}
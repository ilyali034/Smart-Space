package com.smartspace.backend.services;

import com.smartspace.backend.entities.ApiTokenEntity;
import com.smartspace.backend.repositories.ApiTokenRepository;
import com.smartspace.backend.shared.auth.Principal;
import com.smartspace.backend.shared.auth.Role;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.OffsetDateTime;

@Service
public class TokenService {
    private final ApiTokenRepository tokens;
    public TokenService(ApiTokenRepository tokens) { this.tokens = tokens; }

    @Transactional(readOnly = true)
    public Principal verify(String rawToken) {
        if (rawToken == null || rawToken.isBlank()) return null;
        ApiTokenEntity token = tokens.findByTokenHash(hash(rawToken)).orElse(null);
        if (token == null || token.getRevokedAt() != null
                || (token.getExpiresAt() != null && !token.getExpiresAt().isAfter(OffsetDateTime.now()))) return null;
        try {
            return new Principal(token.getId().toString(), Role.fromValue(token.getRole()));
        } catch (IllegalArgumentException ex) {
            return null;
        }
    }

    public static String hash(String rawToken) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(rawToken.getBytes(StandardCharsets.UTF_8));
            return java.util.HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException("SHA-256 is unavailable", ex);
        }
    }
}
package com.smartspace.backend.shared.auth;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus(HttpStatus.FORBIDDEN)
public class ForbiddenException extends AuthException {
    public ForbiddenException(Permission permission) {
        super("missing permission: " + permission.getValue());
    }
}
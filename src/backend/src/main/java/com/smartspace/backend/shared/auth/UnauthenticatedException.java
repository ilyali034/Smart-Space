package com.smartspace.backend.shared.auth;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus(HttpStatus.UNAUTHORIZED)
public class UnauthenticatedException extends AuthException {
    public UnauthenticatedException(String message) {
        super(message);
    }
}
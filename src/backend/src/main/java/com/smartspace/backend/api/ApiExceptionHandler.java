package com.smartspace.backend.api;

import com.smartspace.backend.services.ApiException;
import com.smartspace.backend.entities.InvalidStatusTransitionException;
import com.smartspace.backend.shared.auth.ForbiddenException;
import com.smartspace.backend.shared.auth.UnauthenticatedException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import jakarta.validation.ConstraintViolationException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.http.converter.HttpMessageNotReadableException;

import java.util.Map;

@RestControllerAdvice
public class ApiExceptionHandler {
    @ExceptionHandler(ApiException.class)
    ResponseEntity<Map<String, String>> api(ApiException ex) { return response(ex.getStatus(), ex.getMessage()); }
    @ExceptionHandler(ForbiddenException.class)
    ResponseEntity<Map<String, String>> forbidden(ForbiddenException ex) { return response(HttpStatus.FORBIDDEN, ex.getMessage()); }
    @ExceptionHandler(UnauthenticatedException.class)
    ResponseEntity<Map<String, String>> unauthenticated(UnauthenticatedException ex) { return response(HttpStatus.UNAUTHORIZED, ex.getMessage()); }
    @ExceptionHandler(InvalidStatusTransitionException.class)
    ResponseEntity<Map<String, String>> transition(InvalidStatusTransitionException ex) { return response(HttpStatus.CONFLICT, ex.getMessage()); }
    @ExceptionHandler({MethodArgumentNotValidException.class, HttpMessageNotReadableException.class, IllegalArgumentException.class, ConstraintViolationException.class})
    ResponseEntity<Map<String, String>> invalid(Exception ex) { return response(HttpStatus.UNPROCESSABLE_ENTITY, "request validation failed"); }
    @ExceptionHandler(org.springframework.web.server.ResponseStatusException.class)
    ResponseEntity<Map<String, String>> responseStatus(org.springframework.web.server.ResponseStatusException ex) {
        return response(HttpStatus.valueOf(ex.getStatusCode().value()), ex.getReason() == null ? "request failed" : ex.getReason());
    }
    @ExceptionHandler(Exception.class)
    ResponseEntity<Map<String, String>> unhandled(Exception ex) { return response(HttpStatus.INTERNAL_SERVER_ERROR, "internal server error"); }
    private ResponseEntity<Map<String, String>> response(HttpStatus status, String detail) {
        return ResponseEntity.status(status).body(Map.of("detail", detail));
    }
}
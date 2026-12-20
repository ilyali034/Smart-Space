package backend.src.main.java.com.smartspace.backend.shared;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

public class AuthException extends RuntimeException {
    public AuthException(String message) {
        super(message);
    }
}

@ResponseStatus(HttpStatus.UNAUTHORIZED)
public class UnauthenticatedException extends AuthException {
    public UnauthenticatedException(String message) {
        super(message);
    }
}

@ResponseStatus(HttpStatus.FORBIDDEN)
public class ForbiddenException extends AuthException {
    public ForbiddenException(Permission permission) {
        super("missing permission: " + permission.getValue());
    }
}

package com.smartspace.backend.api;

import com.smartspace.backend.api.dto.AssistantDtos;
import com.smartspace.backend.services.AssistantService;
import com.smartspace.backend.shared.auth.Principal;
import jakarta.validation.Valid;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@ConditionalOnProperty(prefix = "smartspace.assistant", name = "enabled", havingValue = "true")
@RequestMapping("/api/v1/assistant")
public class AssistantController {
    private final AssistantService assistant;
    public AssistantController(AssistantService assistant) { this.assistant = assistant; }

    @PostMapping("/respond")
    public AssistantDtos.Response respond(@AuthenticationPrincipal Principal actor,
                                          @Valid @RequestBody AssistantDtos.Request request) {
        return assistant.respond(actor, request);
    }

    @PostMapping("/sessions/reset")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void reset(@AuthenticationPrincipal Principal actor, @Valid @RequestBody AssistantDtos.Request request) {
        assistant.reset(actor, request.sessionId());
    }
}
package io.github.abdoheddaya.bank.beneficiary.web;

import org.axonframework.modelling.command.AggregateNotFoundException;
import org.axonframework.commandhandling.CommandExecutionException;
import java.util.Map;
import java.util.Set;
import org.springframework.http.*;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.converter.HttpMessageNotReadableException;

@RestControllerAdvice
public class ApiErrors {
    @ExceptionHandler(Exception.class)
    ResponseEntity<ProblemDetail> handle(Exception exception) {
        Throwable cause = exception;
        for (Throwable current = exception; current != null; current = current.getCause()) {
            if (current instanceof CommandExecutionException command && command.getDetails().orElse(null) instanceof Map<?, ?> details
                    && details.get("status") instanceof Number code && Set.of(400, 404, 409).contains(code.intValue())) {
                return ResponseEntity.status(code.intValue()).body(
                        ProblemDetail.forStatusAndDetail(HttpStatus.valueOf(code.intValue()), String.valueOf(details.get("detail"))));
            }
        }
        while (cause.getCause() != null && cause.getCause() != cause) cause = cause.getCause();
        HttpStatus status = HttpStatus.INTERNAL_SERVER_ERROR;
        String detail = "Le service ne peut pas traiter la demande";
        if (exception instanceof MethodArgumentNotValidException validation) {
            status = HttpStatus.BAD_REQUEST;
            detail = validation.getBindingResult().getFieldErrors().stream()
                    .map(error -> error.getField() + ": " + error.getDefaultMessage()).findFirst().orElse("Données invalides");
        } else if (exception instanceof HttpMessageNotReadableException) {
            status = HttpStatus.BAD_REQUEST;
            detail = "Données JSON invalides";
        } else if (cause instanceof java.util.concurrent.TimeoutException) {
            status = HttpStatus.SERVICE_UNAVAILABLE;
            detail = "Service temporairement indisponible";
        } else if (cause instanceof ResponseStatusException response) {
            status = HttpStatus.valueOf(response.getStatusCode().value());
            detail = response.getReason();
        } else if (cause instanceof AccessDeniedException) {
            status = HttpStatus.FORBIDDEN;
            detail = "Accès interdit";
        } else if (cause instanceof AggregateNotFoundException) {
            status = HttpStatus.NOT_FOUND;
            detail = "Élément introuvable";
        } else if (cause instanceof IllegalArgumentException) {
            status = HttpStatus.BAD_REQUEST;
            detail = cause.getMessage();
        } else if (cause instanceof IllegalStateException) {
            status = HttpStatus.CONFLICT;
            detail = cause.getMessage();
        }
        return ResponseEntity.status(status).body(ProblemDetail.forStatusAndDetail(status, detail));
    }
}

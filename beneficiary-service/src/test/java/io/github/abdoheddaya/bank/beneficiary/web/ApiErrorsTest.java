package io.github.abdoheddaya.bank.beneficiary.web;

import org.axonframework.commandhandling.CommandExecutionException;
import org.junit.jupiter.api.Test;
import java.util.Map;
import static org.junit.jupiter.api.Assertions.*;

class ApiErrorsTest {
    private final ApiErrors errors = new ApiErrors();

    @Test
    void preservesBusinessErrorAcrossAxonTransport() {
        var response = errors.handle(new CommandExecutionException("Refus", null, Map.of("status", 409, "detail", "État final")));
        assertEquals(409, response.getStatusCode().value());
        assertEquals("État final", response.getBody().getDetail());
    }

    @Test
    void hidesUnexpectedInternalErrors() {
        var response = errors.handle(new RuntimeException("secret interne"));
        assertEquals(500, response.getStatusCode().value());
        assertFalse(response.getBody().getDetail().contains("secret"));
    }
}

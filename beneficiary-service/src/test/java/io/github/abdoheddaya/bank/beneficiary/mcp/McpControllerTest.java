package io.github.abdoheddaya.bank.beneficiary.mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.github.abdoheddaya.bank.api.*;
import io.github.abdoheddaya.bank.beneficiary.query.BeneficiaryProjection;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.jwt.Jwt;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class McpControllerTest {
    private final BeneficiaryProjection projection = mock(BeneficiaryProjection.class);
    private final McpController controller = new McpController(projection, new ObjectMapper().findAndRegisterModules());
    private final Jwt jwt = Jwt.withTokenValue("test").header("alg", "none").subject("u1").build();

    @Test
    void initializesRealRpc() {
        var response = controller.rpc(new McpRequest("2.0", 1, "initialize", Map.of()), jwt);
        assertTrue(response.getBody().toString().contains("2025-03-26"));
    }

    @Test
    void listsOnlyReadTools() {
        String response = controller.rpc(new McpRequest("2.0", 2, "tools/list", Map.of()), jwt).getBody().toString();
        assertTrue(response.contains("list_beneficiaries"));
        assertTrue(response.contains("readOnlyHint=true"));
        assertFalse(response.contains("create"));
    }

    @Test
    void scopesListToJwtSubject() {
        when(projection.handle(new FindBeneficiariesQuery("u1"))).thenReturn(new BeneficiariesResponse(List.of()));
        var response = controller.rpc(new McpRequest("2.0", 3, "tools/call", Map.of("name", "list_beneficiaries", "arguments", Map.of())), jwt);
        assertTrue(response.getBody().toString().contains("isError=false"));
        verify(projection).handle(new FindBeneficiariesQuery("u1"));
    }

    @Test
    void rejectsWriteTool() {
        var response = controller.rpc(new McpRequest("2.0", 4, "tools/call", Map.of("name", "execute_transfer", "arguments", Map.of())), jwt);
        assertTrue(response.getBody().toString().contains("-32602"));
        verifyNoInteractions(projection);
    }

    @Test
    void cannotOverrideOwner() {
        var response = controller.rpc(new McpRequest("2.0", 5, "tools/call", Map.of("name", "list_beneficiaries", "arguments", Map.of("ownerId", "u2"))), jwt);
        assertTrue(response.getBody().toString().contains("-32602"));
        verifyNoInteractions(projection);
    }
}

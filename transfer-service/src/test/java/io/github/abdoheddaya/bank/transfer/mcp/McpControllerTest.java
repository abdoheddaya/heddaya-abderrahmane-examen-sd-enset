package io.github.abdoheddaya.bank.transfer.mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.github.abdoheddaya.bank.api.*;
import io.github.abdoheddaya.bank.transfer.query.TransferProjection;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.jwt.Jwt;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class McpControllerTest {
    private final TransferProjection projection = mock(TransferProjection.class);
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
        assertTrue(response.contains("list_transfers"));
        assertTrue(response.contains("readOnlyHint=true"));
        assertFalse(response.contains("create"));
    }

    @Test
    void scopesListToJwtSubject() {
        when(projection.handle(new FindTransfersQuery("u1"))).thenReturn(new TransfersResponse(List.of()));
        var response = controller.rpc(new McpRequest("2.0", 3, "tools/call", Map.of("name", "list_transfers", "arguments", Map.of())), jwt);
        assertTrue(response.getBody().toString().contains("isError=false"));
        verify(projection).handle(new FindTransfersQuery("u1"));
    }

    @Test
    void rejectsWriteTool() {
        var response = controller.rpc(new McpRequest("2.0", 4, "tools/call", Map.of("name", "execute_transfer", "arguments", Map.of())), jwt);
        assertTrue(response.getBody().toString().contains("-32602"));
        verifyNoInteractions(projection);
    }

    @Test
    void cannotOverrideOwner() {
        var response = controller.rpc(new McpRequest("2.0", 5, "tools/call", Map.of("name", "list_transfers", "arguments", Map.of("ownerId", "u2"))), jwt);
        assertTrue(response.getBody().toString().contains("-32602"));
        verifyNoInteractions(projection);
    }
}

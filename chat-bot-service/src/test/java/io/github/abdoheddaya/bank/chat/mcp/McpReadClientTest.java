package io.github.abdoheddaya.bank.chat.mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class McpReadClientTest {
    private final ObjectMapper mapper = new ObjectMapper();
    private final McpReadClient client = new McpReadClient(mapper);

    @Test
    void initializesDiscoversAndCallsMcpWithUserToken() throws Exception {
        List<String> methods = new ArrayList<>();
        List<String> headers = new ArrayList<>();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/mcp", exchange -> {
            var body = mapper.readTree(exchange.getRequestBody());
            String method = body.path("method").asText();
            methods.add(method);
            headers.add(exchange.getRequestHeaders().getFirst("Authorization"));
            if (method.equals("notifications/initialized")) {
                exchange.sendResponseHeaders(202, -1);
                exchange.close();
                return;
            }
            Object result = switch (method) {
                case "initialize" -> Map.of("protocolVersion", "2025-03-26", "capabilities", Map.of("tools", Map.of()));
                case "tools/list" -> Map.of("tools", List.of(Map.of("name", "list_transfers")));
                case "tools/call" -> Map.of("content", List.of(Map.of("type", "text", "text", "[{\"id\":\"t1\",\"amount\":250}]")), "isError", false);
                default -> Map.of();
            };
            byte[] bytes = mapper.writeValueAsString(Map.of("jsonrpc", "2.0", "id", body.path("id").asInt(), "result", result)).getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().add("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, bytes.length);
            exchange.getResponseBody().write(bytes);
            exchange.close();
        });
        server.start();
        try {
            String response = client.call("http://127.0.0.1:" + server.getAddress().getPort(), "user-token", "list_transfers", Map.of());
            assertTrue(response.contains("\"amount\":250"));
            assertEquals(List.of("initialize", "notifications/initialized", "tools/list", "tools/call"), methods);
            assertTrue(headers.stream().allMatch("Bearer user-token"::equals));
        } finally {
            server.stop(0);
        }
    }

    @Test
    void writeToolIsBlockedBeforeAnyNetworkRequest() {
        assertThrows(IllegalArgumentException.class,
                () -> client.call("http://127.0.0.1:1", "user-token", "execute_transfer", Map.of()));
    }
}

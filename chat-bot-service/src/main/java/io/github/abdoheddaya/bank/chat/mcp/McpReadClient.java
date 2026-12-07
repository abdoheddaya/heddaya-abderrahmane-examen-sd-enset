package io.github.abdoheddaya.bank.chat.mcp;

import com.fasterxml.jackson.databind.*;
import org.springframework.stereotype.Component;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Component
public class McpReadClient {
    private static final Logger log = LoggerFactory.getLogger(McpReadClient.class);
    private final ObjectMapper mapper;
    private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build();
    private static final Set<String> ALLOWED = Set.of("list_beneficiaries", "get_beneficiary", "list_transfers", "get_transfer");

    public McpReadClient(ObjectMapper mapper) {
        this.mapper = mapper;
    }

    public String call(String baseUrl, String token, String tool, Map<String, Object> arguments) {
        if (!ALLOWED.contains(tool)) throw new IllegalArgumentException("Outil non autorisé");
        try {
            JsonNode initialization = request(baseUrl, token, Map.of("jsonrpc", "2.0", "id", 1, "method", "initialize",
                    "params", Map.of("protocolVersion", "2025-03-26", "capabilities", Map.of(), "clientInfo", Map.of("name", "bank-chat", "version", "1.0.0"))));
            if (!"2025-03-26".equals(initialization.path("result").path("protocolVersion").asText())) throw new IllegalStateException("Version MCP incompatible");
            request(baseUrl, token, Map.of("jsonrpc", "2.0", "method", "notifications/initialized"));
            JsonNode tools = request(baseUrl, token, Map.of("jsonrpc", "2.0", "id", 2, "method", "tools/list", "params", Map.of()));
            boolean found = false;
            for (JsonNode item : tools.path("result").path("tools")) if (tool.equals(item.path("name").asText())) found = true;
            if (!found) throw new IllegalStateException("Outil MCP absent");
            JsonNode response = request(baseUrl, token, Map.of("jsonrpc", "2.0", "id", 3, "method", "tools/call", "params", Map.of("name", tool, "arguments", arguments)));
            if (response.has("error") || response.path("result").path("isError").asBoolean()) return "Lecture impossible : élément introuvable ou paramètres invalides";
            StringBuilder text = new StringBuilder();
            for (JsonNode content : response.path("result").path("content")) {
                if ("text".equals(content.path("type").asText())) text.append(content.path("text").asText());
            }
            log.info("MCP read tool executed: {}", tool);
            return text.toString();
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Appel MCP interrompu", exception);
        } catch (Exception exception) {
            throw new IllegalStateException("Service MCP indisponible", exception);
        }
    }

    private JsonNode request(String url, String token, Map<String, Object> body) throws Exception {
        HttpRequest request = HttpRequest.newBuilder(URI.create(url + "/mcp")).timeout(Duration.ofSeconds(15))
                .header("Content-Type", "application/json").header("Accept", "application/json, text/event-stream")
                .header("MCP-Protocol-Version", "2025-03-26").header("Authorization", "Bearer " + token)
                .POST(HttpRequest.BodyPublishers.ofString(mapper.writeValueAsString(body))).build();
        HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
        if (response.statusCode() == 202) return mapper.createObjectNode();
        if (response.statusCode() != 200) throw new IllegalStateException("Erreur HTTP MCP " + response.statusCode());
        JsonNode json = mapper.readTree(response.body());
        if (json.has("error")) throw new IllegalStateException("Erreur RPC MCP");
        return json;
    }
}

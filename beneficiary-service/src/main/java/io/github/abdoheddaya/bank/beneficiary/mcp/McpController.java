package io.github.abdoheddaya.bank.beneficiary.mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.github.abdoheddaya.bank.api.*;
import io.github.abdoheddaya.bank.beneficiary.query.BeneficiaryProjection;
import org.springframework.http.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@RestController
@RequestMapping("/mcp")
public class McpController {
    private final BeneficiaryProjection projection;
    private final ObjectMapper mapper;

    public McpController(BeneficiaryProjection projection, ObjectMapper mapper) {
        this.projection = projection;
        this.mapper = mapper;
    }

    @PostMapping(produces=MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> rpc(@RequestBody McpRequest request, @AuthenticationPrincipal Jwt jwt) {
        if (!"2.0".equals(request.jsonrpc()) || request.method() == null) return error(request.id(), -32600, "Invalid Request");
        if (request.id() == null) return ResponseEntity.accepted().build();
        try {
            Object result = switch (request.method()) {
                case "initialize" -> Map.of("protocolVersion", "2025-03-26", "capabilities", Map.of("tools", Map.of("listChanged", false)),
                        "serverInfo", Map.of("name", "beneficiary-query-mcp", "version", "1.0.0"));
                case "ping" -> Map.of();
                case "tools/list" -> Map.of("tools", List.of(
                        tool("list_beneficiaries", "Lister les beneficiaries de l'utilisateur connecté", false),
                        tool("get_beneficiary", "Lire un beneficiary de l'utilisateur connecté par identifiant", true)));
                case "tools/call" -> call(request.params(), jwt.getSubject());
                default -> null;
            };
            if (result == null) return error(request.id(), -32601, "Method not found");
            return ResponseEntity.ok(Map.of("jsonrpc", "2.0", "id", request.id(), "result", result));
        } catch (IllegalArgumentException exception) {
            return error(request.id(), -32602, "Invalid params");
        } catch (Exception exception) {
            return error(request.id(), -32603, "Internal error");
        }
    }

    private Map<String, Object> call(Map<String, Object> params, String owner) throws Exception {
        if (params == null || !(params.get("name") instanceof String name)) throw new IllegalArgumentException();
        Object raw = params.getOrDefault("arguments", Map.of());
        if (!(raw instanceof Map<?, ?> arguments)) throw new IllegalArgumentException();
        Object value;
        if (name.equals("list_beneficiaries")) {
            if (!arguments.isEmpty()) throw new IllegalArgumentException();
            value = projection.handle(new FindBeneficiariesQuery(owner)).items();
        } else if (name.equals("get_beneficiary")) {
            if (arguments.size() != 1 || !(arguments.get("id") instanceof String id) || id.isBlank()) throw new IllegalArgumentException();
            value = projection.handle(new FindBeneficiaryQuery(id, owner)).beneficiary();
            if (value == null) return Map.of("content", List.of(Map.of("type", "text", "text", "Élément introuvable")), "isError", true);
        } else {
            throw new IllegalArgumentException();
        }
        return Map.of("content", List.of(Map.of("type", "text", "text", mapper.writeValueAsString(value))), "isError", false);
    }

    private Map<String, Object> tool(String name, String description, boolean id) {
        Map<String, Object> schema = Map.of("type", "object", "properties",
                id ? Map.of("id", Map.of("type", "string", "description", "Identifiant de l'élément")) : Map.of(),
                "required", id ? List.of("id") : List.of(), "additionalProperties", false);
        return Map.of("name", name, "description", description, "inputSchema", schema,
                "annotations", Map.of("readOnlyHint", true, "destructiveHint", false, "idempotentHint", true, "openWorldHint", false));
    }

    private ResponseEntity<?> error(Object id, int code, String message) {
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("jsonrpc", "2.0");
        response.put("id", id);
        response.put("error", Map.of("code", code, "message", message));
        return ResponseEntity.ok(response);
    }
}

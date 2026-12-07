package io.github.abdoheddaya.bank.api;

import java.util.Map;

public record McpRequest(String jsonrpc, Object id, String method, Map<String, Object> params) {
}

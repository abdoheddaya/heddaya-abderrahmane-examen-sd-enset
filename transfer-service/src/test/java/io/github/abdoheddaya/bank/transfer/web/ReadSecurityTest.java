package io.github.abdoheddaya.bank.transfer.web;

import io.github.abdoheddaya.bank.api.*;
import io.github.abdoheddaya.bank.transfer.query.*;
import io.github.abdoheddaya.bank.transfer.mcp.McpController;
import io.github.abdoheddaya.bank.transfer.security.SecurityConfig;
import org.axonframework.eventsourcing.eventstore.EventStore;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import java.util.List;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;

@WebMvcTest(controllers = {TransferQueryController.class, McpController.class})
@Import(SecurityConfig.class)
class ReadSecurityTest {
    @Autowired
    MockMvc mvc;
    @MockitoBean
    JwtDecoder decoder;
    @MockitoBean
    TransferProjection projection;
    @MockitoBean
    TransferRepository repository;
    @MockitoBean
    EventStore eventStore;

    @Test
    void anonymousCannotRead() throws Exception {
        mvc.perform(get("/query/transfers")).andExpect(status().isUnauthorized());
    }

    @Test
    void tokenWithoutUserRoleCannotRead() throws Exception {
        mvc.perform(get("/query/transfers").with(jwt())).andExpect(status().isForbidden());
    }

    @Test
    void userReadsOnlyOwnQuery() throws Exception {
        when(projection.handle(new FindTransfersQuery("u1"))).thenReturn(new TransfersResponse(List.of()));
        mvc.perform(get("/query/transfers").with(jwt().jwt(token -> token.subject("u1"))
                .authorities(new SimpleGrantedAuthority("ROLE_USER"))))
                .andExpect(status().isOk()).andExpect(content().json("[]"));
        verify(projection).handle(new FindTransfersQuery("u1"));
    }

    @Test
    void missingOrForeignItemIsNotFound() throws Exception {
        when(projection.handle(new FindTransferQuery("foreign", "u1"))).thenReturn(new TransferResponse(null));
        mvc.perform(get("/query/transfers/foreign").with(jwt().jwt(token -> token.subject("u1"))
                .authorities(new SimpleGrantedAuthority("ROLE_USER"))))
                .andExpect(status().isNotFound());
    }

    @Test
    void anonymousCannotUseMcp() throws Exception {
        mvc.perform(post("/mcp").contentType("application/json")
                .content("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void mcpRequiresUserRole() throws Exception {
        mvc.perform(post("/mcp").with(jwt()).contentType("application/json")
                .content("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}"))
                .andExpect(status().isForbidden());
    }
}

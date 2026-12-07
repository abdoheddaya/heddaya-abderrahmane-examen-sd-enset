package io.github.abdoheddaya.bank.transfer.command;

import io.github.abdoheddaya.bank.api.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.queryhandling.QueryGateway;
import org.springframework.http.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.net.URI;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.TimeUnit;

@RestController
@RequestMapping("/commands/transfers")
public class TransferCommandController {
    private final CommandGateway commands;
    private final QueryGateway queries;

    public TransferCommandController(CommandGateway commands, QueryGateway queries) {
        this.commands = commands;
        this.queries = queries;
    }

    public record Request(@NotBlank String beneficiaryId, @Pattern(regexp="[0-9]{24}") @NotNull String sourceRib,
                          @NotNull @DecimalMin(value="100", inclusive=false) @Digits(integer=8, fraction=2) BigDecimal amount,
                          @NotBlank @Size(max=500) String description, @NotNull Instant date, @NotNull TransferType type) {}
    public record StatusRequest(@NotNull TransferStatus status) {}

    @PostMapping
    public ResponseEntity<Map<String, String>> create(@Valid @RequestBody Request request, @AuthenticationPrincipal Jwt jwt) throws Exception {
        BeneficiaryResponse response = queries.query(new FindBeneficiaryQuery(request.beneficiaryId(), jwt.getSubject()), BeneficiaryResponse.class).get(5, TimeUnit.SECONDS);
        if (response.beneficiary() == null) throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Bénéficiaire introuvable");
        String id = UUID.randomUUID().toString();
        commands.sendAndWait(new CreateTransferCommand(id, jwt.getSubject(), request.beneficiaryId(), request.sourceRib(), request.amount(), request.description(), request.date(), request.type()));
        return ResponseEntity.created(URI.create("/api/query/transfers/" + id)).body(Map.of("id", id));
    }

    @PutMapping("/{id}/status")
    public Map<String, String> status(@PathVariable String id, @Valid @RequestBody StatusRequest request, @AuthenticationPrincipal Jwt jwt) {
        commands.sendAndWait(new ChangeTransferStatusCommand(id, jwt.getSubject(), request.status()));
        return Map.of("id", id);
    }
}

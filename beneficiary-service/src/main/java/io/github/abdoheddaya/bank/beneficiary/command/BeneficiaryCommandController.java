package io.github.abdoheddaya.bank.beneficiary.command;

import io.github.abdoheddaya.bank.api.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.springframework.http.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.util.*;

@RestController
@RequestMapping("/commands/beneficiaries")
public class BeneficiaryCommandController {
    private final CommandGateway commands;

    public BeneficiaryCommandController(CommandGateway commands) {
        this.commands = commands;
    }

    public record Request(@NotBlank @Size(max=100) String lastName, @NotBlank @Size(max=100) String firstName,
                          @Pattern(regexp="[0-9]{24}") @NotNull String rib, @NotNull PersonType type) {}

    @PostMapping
    public ResponseEntity<Map<String, String>> create(@Valid @RequestBody Request request, @AuthenticationPrincipal Jwt jwt) {
        String id = UUID.randomUUID().toString();
        commands.sendAndWait(new CreateBeneficiaryCommand(id, jwt.getSubject(), request.lastName(), request.firstName(), request.rib(), request.type()));
        return ResponseEntity.created(URI.create("/api/query/beneficiaries/" + id)).body(Map.of("id", id));
    }

    @PutMapping("/{id}")
    public Map<String, String> update(@PathVariable String id, @Valid @RequestBody Request request, @AuthenticationPrincipal Jwt jwt) {
        commands.sendAndWait(new UpdateBeneficiaryCommand(id, jwt.getSubject(), request.lastName(), request.firstName(), request.rib(), request.type()));
        return Map.of("id", id);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        commands.sendAndWait(new DeleteBeneficiaryCommand(id, jwt.getSubject()));
    }
}

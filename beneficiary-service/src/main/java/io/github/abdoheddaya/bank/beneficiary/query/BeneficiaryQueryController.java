package io.github.abdoheddaya.bank.beneficiary.query;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.eventsourcing.eventstore.EventStore;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.List;

@RestController
@RequestMapping("/query/beneficiaries")
public class BeneficiaryQueryController {
    private final BeneficiaryProjection projection;
    private final BeneficiaryRepository repository;
    private final EventStore eventStore;

    public BeneficiaryQueryController(BeneficiaryProjection projection, BeneficiaryRepository repository, EventStore eventStore) {
        this.projection = projection;
        this.repository = repository;
        this.eventStore = eventStore;
    }

    @GetMapping
    public List<BeneficiaryView> list(@AuthenticationPrincipal Jwt jwt) {
        return projection.handle(new FindBeneficiariesQuery(jwt.getSubject())).items();
    }

    @GetMapping("/{id}")
    public BeneficiaryView get(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        BeneficiaryView view = projection.handle(new FindBeneficiaryQuery(id, jwt.getSubject())).beneficiary();
        return view == null ? missing() : view;
    }

    private BeneficiaryView missing() {
        throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Élément introuvable");
    }

    @GetMapping("/{id}/events")
    public List<EventView> events(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        if (repository.findByIdAndOwnerIdAndDeletedFalse(id, jwt.getSubject()).isEmpty()) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Élément introuvable");
        return eventStore.readEvents(id).asStream()
                .map(event -> new EventView(event.getSequenceNumber(), event.getPayloadType().getSimpleName(), event.getTimestamp(), event.getPayload())).toList();
    }
}

package io.github.abdoheddaya.bank.transfer.query;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.eventsourcing.eventstore.EventStore;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.List;

@RestController
@RequestMapping("/query/transfers")
public class TransferQueryController {
    private final TransferProjection projection;
    private final TransferRepository repository;
    private final EventStore eventStore;

    public TransferQueryController(TransferProjection projection, TransferRepository repository, EventStore eventStore) {
        this.projection = projection;
        this.repository = repository;
        this.eventStore = eventStore;
    }

    @GetMapping
    public List<TransferView> list(@AuthenticationPrincipal Jwt jwt) {
        return projection.handle(new FindTransfersQuery(jwt.getSubject())).items();
    }

    @GetMapping("/{id}")
    public TransferView get(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        TransferView view = projection.handle(new FindTransferQuery(id, jwt.getSubject())).transfer();
        return view == null ? missing() : view;
    }

    private TransferView missing() {
        throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Élément introuvable");
    }

    @GetMapping("/{id}/events")
    public List<EventView> events(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        if (repository.findByIdAndOwnerId(id, jwt.getSubject()).isEmpty()) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Élément introuvable");
        return eventStore.readEvents(id).asStream()
                .map(event -> new EventView(event.getSequenceNumber(), event.getPayloadType().getSimpleName(), event.getTimestamp(), event.getPayload())).toList();
    }
}

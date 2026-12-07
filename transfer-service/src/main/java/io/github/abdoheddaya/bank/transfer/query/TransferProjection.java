package io.github.abdoheddaya.bank.transfer.query;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.eventhandling.EventHandler;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.queryhandling.QueryHandler;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
@ProcessingGroup("transfers")
@Transactional
public class TransferProjection {
    private final TransferRepository repository;

    public TransferProjection(TransferRepository repository) {
        this.repository = repository;
    }

    @EventHandler
    public void on(TransferCreatedEvent event) {
        TransferEntity entity = new TransferEntity();
        entity.setId(event.id());
        entity.setOwnerId(event.ownerId());
        entity.setBeneficiaryId(event.beneficiaryId());
        entity.setSourceRib(event.sourceRib());
        entity.setAmount(event.amount());
        entity.setDescription(event.description());
        entity.setDate(event.date());
        entity.setType(event.type());
        entity.setStatus(TransferStatus.PENDING);
        repository.save(entity);
    }

    @EventHandler
    public void on(TransferStatusChangedEvent event) {
        TransferEntity entity = repository.findById(event.id()).orElseThrow();
        entity.setStatus(event.status());
        repository.save(entity);
    }

    @QueryHandler
    public TransfersResponse handle(FindTransfersQuery query) {
        return new TransfersResponse(repository.findByOwnerIdOrderById(query.ownerId()).stream().map(this::view).toList());
    }

    @QueryHandler
    public TransferResponse handle(FindTransferQuery query) {
        return new TransferResponse(repository.findByIdAndOwnerId(query.id(), query.ownerId()).map(this::view).orElse(null));
    }

    public TransferView view(TransferEntity entity) {
        return new TransferView(entity.getId(), entity.getBeneficiaryId(), entity.getSourceRib(), entity.getAmount(), entity.getDescription(), entity.getDate(), entity.getType(), entity.getStatus());
    }
}

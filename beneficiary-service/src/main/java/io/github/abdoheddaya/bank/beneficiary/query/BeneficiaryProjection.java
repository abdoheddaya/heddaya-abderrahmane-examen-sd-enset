package io.github.abdoheddaya.bank.beneficiary.query;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.eventhandling.EventHandler;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.queryhandling.QueryHandler;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
@ProcessingGroup("beneficiaries")
@Transactional
public class BeneficiaryProjection {
    private final BeneficiaryRepository repository;

    public BeneficiaryProjection(BeneficiaryRepository repository) {
        this.repository = repository;
    }

    @EventHandler
    public void on(BeneficiaryCreatedEvent event) {
        BeneficiaryEntity entity = new BeneficiaryEntity();
        entity.setId(event.id());
        entity.setOwnerId(event.ownerId());
        entity.setLastName(event.lastName());
        entity.setFirstName(event.firstName());
        entity.setRib(event.rib());
        entity.setType(event.type());
        repository.save(entity);
    }

    @EventHandler
    public void on(BeneficiaryUpdatedEvent event) {
        BeneficiaryEntity entity = repository.findById(event.id()).orElseThrow();
        entity.setLastName(event.lastName());
        entity.setFirstName(event.firstName());
        entity.setRib(event.rib());
        entity.setType(event.type());
        repository.save(entity);
    }

    @EventHandler
    public void on(BeneficiaryDeletedEvent event) {
        BeneficiaryEntity entity = repository.findById(event.id()).orElseThrow();
        entity.setDeleted(true);
        repository.save(entity);
    }

    @QueryHandler
    public BeneficiariesResponse handle(FindBeneficiariesQuery query) {
        return new BeneficiariesResponse(repository.findByOwnerIdAndDeletedFalseOrderById(query.ownerId()).stream().map(this::view).toList());
    }

    @QueryHandler
    public BeneficiaryResponse handle(FindBeneficiaryQuery query) {
        return new BeneficiaryResponse(repository.findByIdAndOwnerIdAndDeletedFalse(query.id(), query.ownerId()).map(this::view).orElse(null));
    }

    public BeneficiaryView view(BeneficiaryEntity entity) {
        return new BeneficiaryView(entity.getId(), entity.getLastName(), entity.getFirstName(), entity.getRib(), entity.getType());
    }
}

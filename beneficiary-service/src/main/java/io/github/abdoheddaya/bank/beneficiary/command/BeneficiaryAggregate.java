package io.github.abdoheddaya.bank.beneficiary.command;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.eventsourcing.EventSourcingHandler;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.spring.stereotype.Aggregate;
import static org.axonframework.modelling.command.AggregateLifecycle.*;

@Aggregate
public class BeneficiaryAggregate {
    @AggregateIdentifier
    private String id;
    private String ownerId;
    private boolean deleted;

    protected BeneficiaryAggregate() {}

    @CommandHandler
    public BeneficiaryAggregate(CreateBeneficiaryCommand command) {
        validate(command.lastName(), command.firstName(), command.rib(), command.type());
        if (command.ownerId() == null || command.ownerId().isBlank()) throw new IllegalArgumentException("Propriétaire obligatoire");
        apply(new BeneficiaryCreatedEvent(command.id(), command.ownerId(), command.lastName().trim(), command.firstName().trim(), command.rib(), command.type()));
    }

    @CommandHandler
    public void handle(UpdateBeneficiaryCommand command) {
        checkOwner(command.ownerId());
        validate(command.lastName(), command.firstName(), command.rib(), command.type());
        apply(new BeneficiaryUpdatedEvent(id, command.lastName().trim(), command.firstName().trim(), command.rib(), command.type()));
    }

    @CommandHandler
    public void handle(DeleteBeneficiaryCommand command) {
        checkOwner(command.ownerId());
        apply(new BeneficiaryDeletedEvent(id));
    }

    private void checkOwner(String owner) {
        if (!ownerId.equals(owner)) throw new IllegalArgumentException("Bénéficiaire introuvable");
        if (deleted) throw new IllegalStateException("Bénéficiaire supprimé");
    }

    private void validate(String lastName, String firstName, String rib, PersonType type) {
        if (lastName == null || lastName.isBlank() || lastName.length() > 100) throw new IllegalArgumentException("Nom invalide");
        if (firstName == null || firstName.isBlank() || firstName.length() > 100) throw new IllegalArgumentException("Prénom invalide");
        if (!validRib(rib)) throw new IllegalArgumentException("Le RIB doit contenir 24 chiffres");
        if (type == null) throw new IllegalArgumentException("Type de personne obligatoire");
    }

    private boolean validRib(String rib) {
        return rib != null && rib.matches("[0-9]{24}");
    }

    @EventSourcingHandler
    public void on(BeneficiaryCreatedEvent event) {
        id = event.id();
        ownerId = event.ownerId();
    }

    @EventSourcingHandler
    public void on(BeneficiaryDeletedEvent event) {
        deleted = true;
        markDeleted();
    }
}

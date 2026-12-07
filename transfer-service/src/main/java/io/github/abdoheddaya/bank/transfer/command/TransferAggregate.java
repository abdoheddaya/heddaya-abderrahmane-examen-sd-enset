package io.github.abdoheddaya.bank.transfer.command;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.eventsourcing.EventSourcingHandler;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.spring.stereotype.Aggregate;
import java.math.BigDecimal;
import static org.axonframework.modelling.command.AggregateLifecycle.apply;

@Aggregate
public class TransferAggregate {
    @AggregateIdentifier
    private String id;
    private String ownerId;
    private TransferStatus status;

    protected TransferAggregate() {}

    @CommandHandler
    public TransferAggregate(CreateTransferCommand command) {
        if (command.ownerId() == null || command.ownerId().isBlank()) throw new IllegalArgumentException("Propriétaire obligatoire");
        if (command.beneficiaryId() == null || command.beneficiaryId().isBlank()) throw new IllegalArgumentException("Bénéficiaire obligatoire");
        if (command.sourceRib() == null || !command.sourceRib().matches("[0-9]{24}")) throw new IllegalArgumentException("RIB source invalide");
        if (command.amount() == null || command.amount().compareTo(new BigDecimal("100")) <= 0) throw new IllegalArgumentException("Le montant doit être strictement supérieur à 100 DH");
        if (command.amount().scale() > 2) throw new IllegalArgumentException("Deux décimales maximum");
        if (!sufficientBalance(command.sourceRib(), command.amount())) throw new IllegalArgumentException("Solde source insuffisant");
        if (command.type() == null || command.date() == null) throw new IllegalArgumentException("Type et date obligatoires");
        if (command.description() == null || command.description().isBlank() || command.description().length() > 500) throw new IllegalArgumentException("Description invalide");
        apply(new TransferCreatedEvent(command.id(), command.ownerId(), command.beneficiaryId(), command.sourceRib(), command.amount(), command.description().trim(), command.date(), command.type()));
    }

    @CommandHandler
    public void handle(ChangeTransferStatusCommand command) {
        if (!ownerId.equals(command.ownerId())) throw new IllegalArgumentException("Virement introuvable");
        if (status != TransferStatus.PENDING) throw new IllegalStateException("Un état final ne peut plus être modifié");
        if (command.status() == null || command.status() == TransferStatus.PENDING) throw new IllegalStateException("Transition interdite");
        apply(new TransferStatusChangedEvent(id, command.status()));
    }

    private boolean sufficientBalance(String sourceRib, BigDecimal amount) {
        BigDecimal simulatedBalance = new BigDecimal("10000.00");
        return amount.compareTo(simulatedBalance) <= 0;
    }

    @EventSourcingHandler
    public void on(TransferCreatedEvent event) {
        id = event.id();
        ownerId = event.ownerId();
        status = TransferStatus.PENDING;
    }

    @EventSourcingHandler
    public void on(TransferStatusChangedEvent event) {
        status = event.status();
    }
}

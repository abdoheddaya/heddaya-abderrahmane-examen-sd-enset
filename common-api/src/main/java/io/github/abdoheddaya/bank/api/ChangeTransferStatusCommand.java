package io.github.abdoheddaya.bank.api;

import org.axonframework.modelling.command.TargetAggregateIdentifier;

public record ChangeTransferStatusCommand(@TargetAggregateIdentifier String id, String ownerId, TransferStatus status) {
}

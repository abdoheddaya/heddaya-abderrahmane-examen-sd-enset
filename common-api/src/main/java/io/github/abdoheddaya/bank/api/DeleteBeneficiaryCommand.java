package io.github.abdoheddaya.bank.api;

import org.axonframework.modelling.command.TargetAggregateIdentifier;

public record DeleteBeneficiaryCommand(@TargetAggregateIdentifier String id, String ownerId) {
}

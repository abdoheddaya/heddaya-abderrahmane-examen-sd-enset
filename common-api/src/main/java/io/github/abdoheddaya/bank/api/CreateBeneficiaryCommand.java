package io.github.abdoheddaya.bank.api;

import org.axonframework.modelling.command.TargetAggregateIdentifier;



public record CreateBeneficiaryCommand(@TargetAggregateIdentifier String id, String ownerId, String lastName, String firstName, String rib, PersonType type) {
}

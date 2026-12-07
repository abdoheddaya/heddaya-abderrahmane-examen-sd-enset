package io.github.abdoheddaya.bank.api;



public record BeneficiaryCreatedEvent(String id, String ownerId, String lastName, String firstName, String rib, PersonType type) {
}

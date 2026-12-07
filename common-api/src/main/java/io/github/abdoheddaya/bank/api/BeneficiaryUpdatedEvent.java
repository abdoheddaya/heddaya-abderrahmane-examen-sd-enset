package io.github.abdoheddaya.bank.api;



public record BeneficiaryUpdatedEvent(String id, String lastName, String firstName, String rib, PersonType type) {
}

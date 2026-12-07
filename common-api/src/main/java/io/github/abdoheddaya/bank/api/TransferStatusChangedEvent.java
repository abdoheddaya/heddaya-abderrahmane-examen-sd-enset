package io.github.abdoheddaya.bank.api;



public record TransferStatusChangedEvent(String id, TransferStatus status) {
}

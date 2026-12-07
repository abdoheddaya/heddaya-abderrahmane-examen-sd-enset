package io.github.abdoheddaya.bank.api;

import java.math.BigDecimal;
import java.time.Instant;

public record TransferCreatedEvent(String id, String ownerId, String beneficiaryId, String sourceRib, BigDecimal amount, String description, Instant date, TransferType type) {
}

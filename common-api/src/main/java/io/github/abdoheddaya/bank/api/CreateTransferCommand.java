package io.github.abdoheddaya.bank.api;

import java.math.BigDecimal;
import java.time.Instant;
import org.axonframework.modelling.command.TargetAggregateIdentifier;

public record CreateTransferCommand(@TargetAggregateIdentifier String id, String ownerId, String beneficiaryId, String sourceRib, BigDecimal amount, String description, Instant date, TransferType type) {
}

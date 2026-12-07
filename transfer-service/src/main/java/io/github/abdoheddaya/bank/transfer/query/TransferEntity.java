package io.github.abdoheddaya.bank.transfer.query;

import io.github.abdoheddaya.bank.api.*;
import jakarta.persistence.*;
import lombok.*;
import java.math.BigDecimal;
import java.time.Instant;

@Entity
@Table(name = "transfer_view")
@Getter
@Setter
@NoArgsConstructor
public class TransferEntity {
    @Id
    private String id;
    private String ownerId;
    private String beneficiaryId;
    private String sourceRib;
    private BigDecimal amount;
    @Column(length = 500)
    private String description;
    private Instant date;
    @Enumerated(EnumType.STRING)
    private TransferType type;
    @Enumerated(EnumType.STRING)
    private TransferStatus status;
}

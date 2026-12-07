package io.github.abdoheddaya.bank.beneficiary.query;

import io.github.abdoheddaya.bank.api.*;
import jakarta.persistence.*;
import lombok.*;
import java.math.BigDecimal;
import java.time.Instant;

@Entity
@Table(name = "beneficiary_view")
@Getter
@Setter
@NoArgsConstructor
public class BeneficiaryEntity {
    @Id
    private String id;
    private String ownerId;
    private String lastName;
    private String firstName;
    private String rib;
    @Enumerated(EnumType.STRING)
    private PersonType type;
    private boolean deleted;
}

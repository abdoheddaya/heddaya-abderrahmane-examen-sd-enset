package io.github.abdoheddaya.bank.beneficiary.command;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.test.aggregate.AggregateTestFixture;
import org.junit.jupiter.api.*;

class BeneficiaryAggregateTest {
    private AggregateTestFixture<BeneficiaryAggregate> fixture;
    private final String rib = "123456789012345678901234";

    @BeforeEach
    void setup() { fixture = new AggregateTestFixture<>(BeneficiaryAggregate.class); }

    @Test
    void createsBeneficiary() {
        fixture.givenNoPriorActivity()
                .when(new CreateBeneficiaryCommand("b1", "u1", "Heddaya", "Abderrahmane", rib, PersonType.PHYSIQUE))
                .expectSuccessfulHandlerExecution()
                .expectEvents(new BeneficiaryCreatedEvent("b1", "u1", "Heddaya", "Abderrahmane", rib, PersonType.PHYSIQUE));
    }

    @Test
    void rejectsInvalidRib() {
        fixture.givenNoPriorActivity()
                .when(new CreateBeneficiaryCommand("b1", "u1", "Nom", "Prénom", "123", PersonType.MORALE))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }

    @Test
    void updatesOwnedBeneficiary() {
        fixture.given(new BeneficiaryCreatedEvent("b1", "u1", "Nom", "Prénom", rib, PersonType.PHYSIQUE))
                .when(new UpdateBeneficiaryCommand("b1", "u1", "Société", "SARL", rib, PersonType.MORALE))
                .expectEvents(new BeneficiaryUpdatedEvent("b1", "Société", "SARL", rib, PersonType.MORALE));
    }

    @Test
    void rejectsAnotherOwner() {
        fixture.given(new BeneficiaryCreatedEvent("b1", "u1", "Nom", "Prénom", rib, PersonType.PHYSIQUE))
                .when(new DeleteBeneficiaryCommand("b1", "u2"))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }

    @Test
    void deletesOwnedBeneficiary() {
        fixture.given(new BeneficiaryCreatedEvent("b1", "u1", "Nom", "Prénom", rib, PersonType.PHYSIQUE))
                .when(new DeleteBeneficiaryCommand("b1", "u1"))
                .expectEvents(new BeneficiaryDeletedEvent("b1")).expectMarkedDeleted();
    }
}

package io.github.abdoheddaya.bank.transfer.command;

import io.github.abdoheddaya.bank.api.*;
import org.axonframework.test.aggregate.AggregateTestFixture;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;
import java.math.BigDecimal;
import java.time.Instant;

class TransferAggregateTest {
    private AggregateTestFixture<TransferAggregate> fixture;
    private final String rib = "123456789012345678901234";
    private final Instant date = Instant.parse("2026-12-07T10:00:00Z");

    @BeforeEach
    void setup() { fixture = new AggregateTestFixture<>(TransferAggregate.class); }

    private TransferCreatedEvent created() {
        return new TransferCreatedEvent("t1", "u1", "b1", rib, new BigDecimal("150"), "Test", date, TransferType.NORMAL);
    }

    @ParameterizedTest
    @ValueSource(strings={"100.01", "150", "10000.00"})
    void acceptsValidAmount(String amount) {
        fixture.givenNoPriorActivity()
                .when(new CreateTransferCommand("t1", "u1", "b1", rib, new BigDecimal(amount), "Test", date, TransferType.INSTANTANE))
                .expectSuccessfulHandlerExecution()
                .expectEvents(new TransferCreatedEvent("t1", "u1", "b1", rib, new BigDecimal(amount), "Test", date, TransferType.INSTANTANE));
    }

    @ParameterizedTest
    @ValueSource(strings={"-1", "0", "99.99", "100", "10000.01", "200.001"})
    void rejectsInvalidAmount(String amount) {
        fixture.givenNoPriorActivity()
                .when(new CreateTransferCommand("t1", "u1", "b1", rib, new BigDecimal(amount), "Test", date, TransferType.NORMAL))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }

    @ParameterizedTest
    @EnumSource(value=TransferStatus.class, names={"EXECUTED", "REJECTED", "CANCELED"})
    void acceptsFinalState(TransferStatus status) {
        fixture.given(created()).when(new ChangeTransferStatusCommand("t1", "u1", status))
                .expectEvents(new TransferStatusChangedEvent("t1", status));
    }

    @ParameterizedTest
    @CsvSource({"EXECUTED,PENDING", "EXECUTED,REJECTED", "EXECUTED,CANCELED", "EXECUTED,EXECUTED",
               "REJECTED,EXECUTED", "REJECTED,PENDING", "REJECTED,REJECTED", "REJECTED,CANCELED",
               "CANCELED,EXECUTED", "CANCELED,PENDING", "CANCELED,REJECTED", "CANCELED,CANCELED"})
    void rejectsAllTransitionsFromFinalState(TransferStatus before, TransferStatus after) {
        fixture.given(created(), new TransferStatusChangedEvent("t1", before))
                .when(new ChangeTransferStatusCommand("t1", "u1", after))
                .expectException(IllegalStateException.class).expectNoEvents();
    }

    @Test
    void rejectsPendingToPending() {
        fixture.given(created()).when(new ChangeTransferStatusCommand("t1", "u1", TransferStatus.PENDING))
                .expectException(IllegalStateException.class).expectNoEvents();
    }

    @Test
    void rejectsAnotherOwner() {
        fixture.given(created()).when(new ChangeTransferStatusCommand("t1", "u2", TransferStatus.EXECUTED))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }
}

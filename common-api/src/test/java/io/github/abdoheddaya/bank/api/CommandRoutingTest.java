package io.github.abdoheddaya.bank.api;

import org.axonframework.commandhandling.GenericCommandMessage;
import org.axonframework.commandhandling.distributed.AnnotationRoutingStrategy;
import org.junit.jupiter.api.Test;
import java.math.BigDecimal;
import java.time.Instant;
import static org.junit.jupiter.api.Assertions.assertEquals;

class CommandRoutingTest {
    private final AnnotationRoutingStrategy routing = AnnotationRoutingStrategy.builder().build();

    @Test
    void creationRoutesToBeneficiaryIdentifier() {
        var command = new CreateBeneficiaryCommand("b1", "u1", "Nom", "Prénom", "123456789012345678901234", PersonType.PHYSIQUE);
        assertEquals("b1", routing.getRoutingKey(GenericCommandMessage.asCommandMessage(command)));
    }

    @Test
    void creationRoutesToTransferIdentifier() {
        var command = new CreateTransferCommand("t1", "u1", "b1", "123456789012345678901234", new BigDecimal("150"), "Test", Instant.now(), TransferType.NORMAL);
        assertEquals("t1", routing.getRoutingKey(GenericCommandMessage.asCommandMessage(command)));
    }
}

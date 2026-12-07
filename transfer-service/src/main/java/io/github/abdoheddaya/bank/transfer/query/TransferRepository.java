package io.github.abdoheddaya.bank.transfer.query;

import org.springframework.data.jpa.repository.JpaRepository;
import java.util.*;

public interface TransferRepository extends JpaRepository<TransferEntity, String> {
    List<TransferEntity> findByOwnerIdOrderById(String ownerId);
    Optional<TransferEntity> findByIdAndOwnerId(String id, String ownerId);
}

package io.github.abdoheddaya.bank.beneficiary.query;

import org.springframework.data.jpa.repository.JpaRepository;
import java.util.*;

public interface BeneficiaryRepository extends JpaRepository<BeneficiaryEntity, String> {
    List<BeneficiaryEntity> findByOwnerIdAndDeletedFalseOrderById(String ownerId);
    Optional<BeneficiaryEntity> findByIdAndOwnerIdAndDeletedFalse(String id, String ownerId);
}

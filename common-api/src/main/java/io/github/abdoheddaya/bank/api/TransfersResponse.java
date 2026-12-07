package io.github.abdoheddaya.bank.api;

import java.util.List;

public record TransfersResponse(List<TransferView> items) {
}

package io.github.abdoheddaya.bank.api;

import java.time.Instant;

public record EventView(long sequence, String type, Instant date, Object payload) {
}

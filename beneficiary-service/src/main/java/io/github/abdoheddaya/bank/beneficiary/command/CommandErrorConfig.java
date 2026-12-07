package io.github.abdoheddaya.bank.beneficiary.command;

import org.axonframework.commandhandling.CommandExecutionException;
import org.axonframework.commandhandling.CommandBus;
import org.springframework.beans.factory.SmartInitializingSingleton;
import org.axonframework.modelling.command.AggregateNotFoundException;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import java.util.Map;

@Configuration
public class CommandErrorConfig {
    @Bean
    SmartInitializingSingleton commandErrors(CommandBus commandBus) {
        return () -> commandBus.registerHandlerInterceptor((unit, chain) -> {
                    try {
                        return chain.proceed();
                    } catch (AggregateNotFoundException exception) {
                        throw failure(exception, 404, "Élément introuvable");
                    } catch (IllegalArgumentException exception) {
                        throw failure(exception, 400, exception.getMessage());
                    } catch (IllegalStateException exception) {
                        throw failure(exception, 409, exception.getMessage());
                    }
                });
    }

    private CommandExecutionException failure(Exception cause, int status, String message) {
        return new CommandExecutionException(message, cause, Map.of("status", status, "detail", message));
    }
}

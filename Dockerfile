FROM eclipse-temurin:21-jdk-alpine AS build
WORKDIR /workspace
COPY .mvn .mvn
COPY mvnw pom.xml ./
COPY common-api common-api
COPY discovery-service discovery-service
COPY config-service config-service
COPY gateway-service gateway-service
COPY beneficiary-service beneficiary-service
COPY transfer-service transfer-service
COPY chat-bot-service chat-bot-service
RUN --mount=type=cache,target=/root/.m2 chmod +x mvnw && ./mvnw -B -ntp package -DskipTests
ARG SERVICE
RUN cp ${SERVICE}/target/${SERVICE}-0.0.1-SNAPSHOT.jar /workspace/app.jar

FROM eclipse-temurin:21-jre-alpine
RUN addgroup -S bank && adduser -S bank -G bank && mkdir /data && chown bank:bank /data
WORKDIR /app
COPY --from=build /workspace/app.jar app.jar
USER bank
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=65 -XX:+UseSerialGC"
ENTRYPOINT ["java", "-jar", "app.jar"]

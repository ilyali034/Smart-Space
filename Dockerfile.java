# Build and test the Java 21 Spring Boot backend.
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /workspace

# Resolve dependencies before copying sources so Docker can cache this layer.
COPY src/backend/pom.xml ./src/backend/pom.xml
RUN mvn -B -f src/backend/pom.xml dependency:go-offline

COPY src/backend/src ./src/backend/src
RUN mvn -B -f src/backend/pom.xml clean verify

# Minimal non-root runtime image.
FROM eclipse-temurin:21-jre-alpine AS runtime
RUN apk add --no-cache wget \
    && addgroup -S app \
    && adduser -S -G app -u 10001 app
WORKDIR /app
COPY --from=build --chown=app:app /workspace/src/backend/target/backend-*.jar /app/app.jar
USER 10001:10001

EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=4s --start-period=30s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/api/v1/health || exit 1

ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75.0", "-Djava.security.egd=file:/dev/./urandom", "-jar", "/app/app.jar"]

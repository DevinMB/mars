# MARS Flink image: a pinned Flink release plus the connectors MARS ships with.
#
# Everything is baked in at build time. Nothing is downloaded when a container
# starts, so a cold boot does not depend on Maven Central or GitHub being up.
FROM flink:2.2.1-java17

ARG FLINK_KAFKA_VERSION=5.0.0-2.2
ARG KAFKA_CLIENTS_VERSION=3.9.2
ARG MAVEN_CENTRAL=https://repo1.maven.org/maven2
ARG MAVEN_MIRROR=https://maven-central.storage-download.googleapis.com/maven2

USER root

# Ubuntu security fixes land between Flink image releases; the Trivy gate fails
# on fixable HIGH and CRITICAL findings, so pick them up at build time.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*

# Kafka connector + its client. Fetched at build time, verified non-empty.
# Retries + mirror fallback prevent transient Maven Central 429s on shared CI runners.
RUN set -eux; \
    fetch_jar() { \
      rel="$1"; out="$2"; \
      curl -fsSL --retry 3 --retry-delay 5 --retry-all-errors -o "$out" "${MAVEN_CENTRAL}/${rel}" \
        || curl -fsSL --retry 3 --retry-delay 5 --retry-all-errors -o "$out" "${MAVEN_MIRROR}/${rel}"; \
      test -s "$out"; \
    }; \
    fetch_jar "org/apache/flink/flink-connector-kafka/${FLINK_KAFKA_VERSION}/flink-connector-kafka-${FLINK_KAFKA_VERSION}.jar" \
      /opt/flink/lib/flink-connector-kafka.jar; \
    fetch_jar "org/apache/kafka/kafka-clients/${KAFKA_CLIENTS_VERSION}/kafka-clients-${KAFKA_CLIENTS_VERSION}.jar" \
      /opt/flink/lib/kafka-clients.jar

# The Prometheus reporter already sits in /opt/flink/plugins/metrics-prometheus and
# is picked up by Flink's plugin loader, so it needs no copy onto the classpath.

# MARS connectors, built from the mars-connectors repo.
COPY jars/ /opt/flink/lib/

# Checkpoint and savepoint root. Creating it here with the right ownership matters:
# Docker seeds a new named volume from the image path, so a volume mounted at
# /flink-state inherits flink:flink. Without this the volume is root-owned and every
# job fails at submission with "Failed to create directory for shared state".
RUN mkdir -p /flink-state/checkpoints /flink-state/savepoints \
    && chown -R flink:flink /flink-state /opt/flink/lib

USER flink

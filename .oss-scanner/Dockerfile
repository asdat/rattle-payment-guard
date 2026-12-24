# Offline test image for OSS Scanner.
#
#   docker build -f .oss-scanner/Dockerfile -t oss-rattle-payment-guard .
#   docker run --rm --network none oss-rattle-payment-guard            # runs ./check.sh
#
# Everything the symbolic checks need (Rust 1.92.0, Python 3.12, z3-solver 4.15.4.0)
# is installed at build time, and the project is compiled once so the container
# needs no network. The pinned Rattle toolchain (the same revision and compiler
# digest as asdat/setup-rattle v1.1.0) is installed into /opt/rattle:
#   - the upstream source tree at the pinned revision is always fetched;
#   - the compiler is installed only when RATTLE_BINARY_URL is given (checked
#     against RATTLE_SHA256) or RATTLE_FROM_SOURCE=1 (4-6 h, 32 GiB RAM,
#     Linux x86-64 with AVX2). Neither is required by ./check.sh; the compiler is
#     only needed for the native AnTT proof (./native.sh), which also needs Bazel.

FROM rust:1.92.0-slim-bookworm AS rust

FROM python:3.12-slim-bookworm
ARG RATTLE_REV=3237c1496bb7566637d2bacf51c67d8c984d4e56
ARG RATTLE_SHA256=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
ARG RATTLE_BINARY_URL=
ARG RATTLE_FROM_SOURCE=0

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gcc git libc6-dev \
 && rm -rf /var/lib/apt/lists/*

COPY --from=rust /usr/local/rustup /usr/local/rustup
COPY --from=rust /usr/local/cargo /usr/local/cargo
ENV RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/usr/local/cargo \
    PATH=/usr/local/cargo/bin:$PATH \
    RUSTUP_TOOLCHAIN=1.92.0 \
    RATTLE_HOME=/opt/rattle/source/rattle \
    PYTHONDONTWRITEBYTECODE=1

RUN python3 -m pip install --no-cache-dir z3-solver==4.15.4.0

# Pinned Rattle toolchain, mirroring asdat/setup-rattle install.sh.
RUN set -eu; \
    git init -q /opt/rattle/source; \
    git -C /opt/rattle/source fetch --quiet --depth=1 https://github.com/anthropics/rattle.git "$RATTLE_REV"; \
    git -C /opt/rattle/source checkout --quiet --detach FETCH_HEAD; \
    test "$(git -C /opt/rattle/source rev-parse HEAD)" = "$RATTLE_REV"; \
    if [ -n "$RATTLE_BINARY_URL" ]; then \
        case "$RATTLE_BINARY_URL" in https://*) ;; *) echo 'RATTLE_BINARY_URL must be HTTPS' >&2; exit 1;; esac; \
        curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
             --retry 3 -o /tmp/rattle "$RATTLE_BINARY_URL"; \
        echo "$RATTLE_SHA256  /tmp/rattle" | sha256sum -c -; \
        install -D -m 755 /tmp/rattle "$RATTLE_HOME/build/rattle"; rm /tmp/rattle; \
    elif [ "$RATTLE_FROM_SOURCE" = 1 ]; then \
        (cd /opt/rattle/source/antt && rustup target add x86_64-unknown-linux-musl); \
        (cd "$RATTLE_HOME" && ./bootstrap.sh); \
        echo "$RATTLE_SHA256  $RATTLE_HOME/build/rattle" | sha256sum -c -; \
    else \
        echo 'Rattle source installed; compiler skipped (set RATTLE_BINARY_URL or RATTLE_FROM_SOURCE=1).'; \
    fi

WORKDIR /src
COPY . .
RUN rm -rf build && ./compile.sh
CMD ["./check.sh"]

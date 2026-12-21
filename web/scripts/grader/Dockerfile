# Build from stdin with no checkout as context. Only Chrome runs in this image.
FROM debian:bookworm-slim@sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818
RUN apt-get update && apt-get install -y --no-install-recommends chromium-headless-shell fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
USER 10001:10001
ENV HOME=/tmp
WORKDIR /tmp
# The nonprivileged container is the boundary here. This fixture-only target
# cannot create a nested Chromium user namespace under Docker's default seccomp.
ENTRYPOINT ["/bin/sh", "-ec", "exec timeout -k 3 90 /usr/lib/chromium/chromium-headless-shell --no-sandbox --disable-gpu --disable-background-networking --user-data-dir=/tmp/profile --remote-debugging-pipe 3<&0 4>&1 >/dev/null"]

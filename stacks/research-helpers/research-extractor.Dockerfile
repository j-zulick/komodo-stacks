# research-extractor with Debian's security updates and without the Node packages it never uses. The base image exists only
# on server-a. Building this needs Debian's package servers.
ARG BASE=local/research-extractor:komodo-20261201

# 1. Debian's updates for what is already installed. The worker opens outside pages in Chromium and outside PDFs in poppler.
FROM ${BASE} AS updated
# Change this date together with the image tag: a new date makes the build ask Debian again instead of reusing a cached step.
ARG UPDATES=20261225
USER 0:0
RUN set -eu; export DEBIAN_FRONTEND=noninteractive; echo "Debian updates, $UPDATES"; \
    apt-get update -o APT::Update::Error-Mode=any; \
    apt-get upgrade -y --with-new-pkgs --no-install-recommends -o Dpkg::Options::=--force-confold; \
    held=$(apt-mark showhold); [ -z "$held" ] || { echo "held back: $held"; exit 1; }; \
    left=$(LC_ALL=C apt-get -s dist-upgrade); \
    echo "$left" | grep -q '^0 upgraded, 0 newly installed, 0 to remove and 0 not upgraded' || { echo "not updated: $left"; exit 1; }; \
    has=$(dpkg-query -W -f '${Version}' chromium); \
    dpkg --compare-versions "$has" ge 156.0.8078.159 || { echo "Chromium is still $has"; exit 1; }; \
    apt-get clean; rm -rf /var/lib/apt/lists/*
USER 1000:1000

# 2. The worker is Python; the old Node gateway it was built on left npm, corepack, yarn and its own node_modules behind,
# with outdated undici, tar, brace-expansion and domutils. Node itself stays.
FROM updated
USER 0:0
# /opt/worker (the worker's Python and what it carries) is left alone.
RUN set -eu; \
    find / -xdev -path /opt/worker -prune -o -name node_modules -prune -exec rm -rf {} +; \
    rm -rf /opt/yarn-v* /root/.npm /root/.cache /home/node/.npm /home/node/.cache; \
    for f in npm npx corepack yarn yarnpkg pnpm pnpx; do rm -f "/usr/local/bin/$f"; done; \
    left=$(find / -xdev -path /opt/worker -prune -o \( -name node_modules -o -path '/opt/yarn-v*' \) -print); \
    [ -z "$left" ] || { echo "still there: $left"; exit 1; }
USER 1000:1000

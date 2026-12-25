# research-extractor without the Node packages it never uses. The worker is Python; the old Node gateway it was built on
# left npm, corepack, yarn and its own node_modules behind, with outdated undici, tar, brace-expansion and domutils.
# Everything else, Node itself included, stays exactly as in the base image, which exists only on server-a.
ARG BASE=local/research-extractor:komodo-20261201
FROM ${BASE}
USER 0:0
# /opt/worker (the worker's Python and what it carries) is left alone.
RUN set -eu; \
    find / -xdev -path /opt/worker -prune -o -name node_modules -prune -exec rm -rf {} +; \
    rm -rf /opt/yarn-v* /root/.npm /root/.cache /home/node/.npm /home/node/.cache; \
    for f in npm npx corepack yarn yarnpkg pnpm pnpx; do rm -f "/usr/local/bin/$f"; done; \
    left=$(find / -xdev -path /opt/worker -prune -o \( -name node_modules -o -path '/opt/yarn-v*' \) -print); \
    [ -z "$left" ] || { echo "still there: $left"; exit 1; }
USER 1000:1000

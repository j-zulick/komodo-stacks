# n8n with room for community nodes. The LangChain nodes ship with n8n; nothing extra is installed for them.
# Upgrade: change the version and the digest below (Docker follows the digest), open a release PR, and let Komodo
# rebuild the stack after merge.
# Pinned to the exact amd64 image; n8n publishes the same version on its GitHub registry and on Docker Hub.
FROM ghcr.io/n8n-io/n8n:1.123.112@sha256:1808e70fe00b929697aeb63b07e4eb7c848444dede064333797092695ddb51a2

USER root
# A writable folder for community nodes that are added later.
RUN mkdir -p /data/nodes && chown -R node:node /data
USER node

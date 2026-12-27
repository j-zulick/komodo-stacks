# n8n with room for community nodes. The LangChain nodes ship with n8n; nothing extra is installed for them.
# Upgrade: change the version and the digest below (Docker follows the digest), open a release PR, and let Komodo
# rebuild the stack after merge.
# Pinned to the release's own digest; n8n publishes the same version on its GitHub registry and on Docker Hub.
# Never go back to 1.x by changing this file: version 2 changes the database. Going back needs the backup from before.
FROM ghcr.io/n8n-io/n8n:2.50.20@sha256:3c9a1d50887db9e6b4ba90cc68528c92ec0bf13527be0ad9ef3220434e456899

USER root
# A writable folder for community nodes that are added later.
RUN mkdir -p /data/nodes && chown -R node:node /data
USER node

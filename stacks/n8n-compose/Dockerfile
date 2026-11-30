# n8n with room for community nodes. The LangChain nodes ship with n8n; nothing extra is installed for them.
# Upgrade: change the version below, open a release PR, and let Komodo rebuild the stack after merge.
FROM docker.n8n.io/n8nio/n8n:1.123.10

USER root
# A writable folder for community nodes that are added later.
RUN mkdir -p /data/nodes && chown -R node:node /data
USER node

# Stand-in for the server's research-extractor image, for CI only: the same tools and the same outdated Node packages,
# without the worker's own code. `-t bookworm` takes the older versions, without Debian's security updates, so CI can
# see them being updated. The real image is not published.
# The old versions of undici, tar, brace-expansion and domutils below stay on purpose: CI checks that they are removed.
FROM node:24-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends -t bookworm chromium python3 python3-venv python3-pil \
      poppler-utils tesseract-ocr tesseract-ocr-eng fonts-dejavu-core && rm -rf /var/lib/apt/lists/* && python3 -m venv /opt/worker \
 && /opt/worker/bin/pip install --no-cache-dir -q playwright==1.55.0 \
 && mkdir -p /opt/worker/lib/keep/node_modules && echo keep > /opt/worker/lib/keep/node_modules/file
RUN mkdir -p /app && cd /app && npm init -y >/dev/null \
 && npm install --ignore-scripts undici@6.28.0 tar@7.5.22 brace-expansion@5.0.9 domutils@3.2.2 \
 && mkdir -p /srv/linked /home/node/.cache/node/corepack && ln -s /app/node_modules /srv/linked/node_modules \
 && echo cached > /home/node/.cache/node/corepack/file
USER 1000:1000
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 OMP_THREAD_LIMIT=1
ENTRYPOINT ["/opt/worker/bin/python"]

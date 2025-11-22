# Latest n8n official image
FROM n8nio/n8n:latest

# Change to root to install packages
USER root

# 1. Install Python 3, PIP e dependencies
RUN apk add --update --no-cache python3 py3-pip build-base

# 2. Install uv (Astral)
RUN pip3 install uv --break-system-packages

# 3. Define work directory for scripts
WORKDIR /data

# 4. Create folders and adjust permissions
RUN mkdir -p /data/src /data/logs /data/.venv && \
    chown -R node:node /data

# Change back to default user
USER node

# Reset original ENTRYPOINT
ENTRYPOINT []

CMD ["sh", "-c", "cd /data && uv sync && n8n"]

# Dockerfile — Scale-to-Zero Cloud Run Container for Project Dreamland v10.0 (@Dream / dream-mcp-cortex)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/src \
    DREAMLAND_GCS_BUCKET=goldrater-aurora-artifacts \
    PORT=8080

WORKDIR /app

COPY requirements.txt pyproject.toml ./
COPY src/ /app/src/
COPY docs/dreamland/sidecars ./docs/dreamland/sidecars

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --no-deps . \
    && useradd --create-home --uid 10001 dreamuser \
    && mkdir -p /tmp/dreamland_v100 \
    && chown -R dreamuser:dreamuser /app /tmp/dreamland_v100

USER dreamuser

# Build-time deterministic 10-tool MCP protocol & 512-dim SVD null-space invariance smoke gate
RUN python3 -m dream_mcp.server --smoke \
    && python3 -c "from dream_mcp import DREAM_RESOURCE_NAME; from dream_mcp.server import app, DREAM_TOOL_NAMES; assert app is not None and DREAM_RESOURCE_NAME == 'Dream' and len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES) and 'dream_open_collider' in DREAM_TOOL_NAMES"

EXPOSE 8080

CMD ["python3", "-m", "dream_mcp.server"]

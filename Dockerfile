# Dockerfile — Scale-to-Zero Cloud Run Container for Project Dreamland v11.0 (@Dream / dream-mcp-cortex)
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
COPY data/ /app/data/
COPY firmware/ /app/firmware/
COPY hardware/ /app/hardware/
COPY docs/dreamland/sidecars ./docs/dreamland/sidecars

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --no-deps . \
    && useradd --create-home --uid 10001 dreamuser \
    && mkdir -p /tmp/dreamland_v110 \
    && chown -R dreamuser:dreamuser /app /tmp/dreamland_v110

USER dreamuser

# Build-time deterministic 10-tool MCP protocol, Z3/SciPy parity, public benchmarks, RP2350 PIO PDM & 512-dim SVD smoke gate
RUN python3 -m dream_mcp.server --smoke \
    && python3 -c "from dream_mcp import DREAM_RESOURCE_NAME, VERSION; from dream_mcp.server import app, DREAM_TOOL_NAMES; from dreamland.rational_matrix_proof import get_solver_backend_info, verify_polyhedral_feasibility_z3; from dreamland.public_benchmarks import load_public_benchmark_anonymized; from dreamland.acoustic_3d_simplex import verify_rp2350_pio_pdm_firmware; from dreamland.xreal_aura_dock import XRealBundleProfileRegistry; bi = get_solver_backend_info(); assert bi['scipy_available'] is True and bi['z3_available'] is True, bi; zres = verify_polyhedral_feasibility_z3(['x >= 1', 'x + y == 3'], ['x', 'y']); assert zres['backend'] == 'z3_smt' and zres['feasible'] is True, zres; pb = load_public_benchmark_anonymized('public:nist_wampler'); assert pb['row_count'] == 21; fw = verify_rp2350_pio_pdm_firmware('/app'); assert fw['rp2350_pio_pdm_firmware_verified'] is True, fw; xa = XRealBundleProfileRegistry().audit_bundle_profiles(); assert xa['xreal_3profile_dock_verified'] is True, xa; assert app is not None and VERSION == '15.0.0' and DREAM_RESOURCE_NAME == 'Dream' and len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES) and 'dream_open_collider' in DREAM_TOOL_NAMES"

EXPOSE 8080

CMD ["python3", "-m", "dream_mcp.server"]

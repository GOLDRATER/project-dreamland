-- =============================================================================
-- Project Dreamland v7.0 — Dormant Federated MVCC Cognitive Microkernel DDL
-- Target (DORMANT — $0.00/mo idle spend): Google Cloud Spanner (100 PU)
-- Governance: DO NOT PROVISION until empirical contention trigger fires:
--   p95_cas_retries > 2.0 OR concurrent_surface_writes_per_sec > 5.0
--   AND human_fiduciary_signoff_required == TRUE (38 CFR 4.16 / Track A).
-- =============================================================================

CREATE TABLE SurfaceLeases (
  session_id        STRING(128) NOT NULL,
  fencing_token     INT64 NOT NULL,
  surface_id        STRING(128) NOT NULL,
  issued_at         TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp = true),
  ttl_seconds       FLOAT64 NOT NULL,
  status            STRING(32) NOT NULL,
) PRIMARY KEY (session_id, fencing_token);

CREATE TABLE WorkingMemoryFrames (
  session_id        STRING(128) NOT NULL,
  namespace         STRING(128) NOT NULL,
  slot_key          STRING(256) NOT NULL,
  revision          INT64 NOT NULL,
  parent_revision   INT64 NOT NULL,
  fencing_token     INT64 NOT NULL,
  surface_id        STRING(128) NOT NULL,
  effective_taint   INT64 NOT NULL,
  claimed_taint     INT64 NOT NULL,
  depends_on_json   STRING(MAX) NOT NULL,
  patch_ops_json    STRING(MAX) NOT NULL,
  value_inline_json STRING(MAX),
  cas_sha256        STRING(64),
  rebased_from_rev  INT64,
  committed_at      TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp = true),
) PRIMARY KEY (session_id, namespace, slot_key, revision);

CREATE INDEX WorkingMemoryFramesByTaint
  ON WorkingMemoryFrames (session_id, effective_taint, namespace);

CREATE TABLE ContentAddressedBlobs (
  sha256             STRING(64) NOT NULL,
  gcs_uri            STRING(512) NOT NULL,
  uncompressed_bytes INT64 NOT NULL,
  compressed_bytes   INT64 NOT NULL,
  encoding           STRING(32) NOT NULL,
  created_at         TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp = true),
) PRIMARY KEY (sha256);

CREATE TABLE TaintFlowAuditLog (
  session_id        STRING(128) NOT NULL,
  event_id          STRING(64) NOT NULL,
  namespace         STRING(128) NOT NULL,
  slot_key          STRING(256) NOT NULL,
  surface_id        STRING(128) NOT NULL,
  effective_taint   INT64 NOT NULL,
  ceiling_taint     INT64 NOT NULL,
  decision          STRING(32) NOT NULL,
  reason            STRING(512) NOT NULL,
  recorded_at       TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp = true),
) PRIMARY KEY (session_id, event_id);

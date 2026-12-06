# Atlas Requests

Entries added by the Atlas Architect, on request only, per
`atlas/docs/adr/0003-cross-repo-current-md-sync.md`. The Architect only opens entries;
resolving and clearing them belongs to this repository's own agent. This repository's
agent never edits or removes an entry except to mark it resolved once it genuinely is.

## Open

### 2026-11-24 — add a second allowlisted MCP source: calendar (via Nexus MCP)

Category: suggestion

Atlas has approved Nova's first ADR-0010 scope expansion: a second, daily-use data source — the user's Google Calendar — so Nova's real-world usefulness (ADR-0010 criterion 5) can be evaluated. The calendar is served by a new read-only connector service, **Nexus MCP** (repo `nexus-mcp`), being built starting 2026-11-25; its first module is a read-only Google Calendar connector exposing MCP tools (e.g. `list_events` / events within a date range) over streamable HTTP on the `atlas` network, same pattern as `constellation-mcp`.

Nova's side, once Nexus MCP is reachable: add `calendar` to the data-class allowlist and mount the Nexus MCP calendar source as a second MCP source (alongside `constellation`), via the existing config/allowlist mechanism — no new integration in Nova itself (Nova stays a thin read-only consumer; the Google credentials live in Nexus MCP, not here). Note the ADR-0011 §4 data posture: full calendar event content, including any health-adjacent entries the user put in their own calendar, will reach the cloud model — a deliberate, operator-accepted narrowing, distinct from and not weakening the permanent Vitae/photos source deny (no medical source is mounted).

Not actionable until Nexus MCP exposes its MCP endpoint; filed now so the dependency is visible.

Reference: `atlas/docs/adr/0011-nova-external-source-connector-service.md`, `atlas/docs/adr/0009-nova-personal-assistant-data-boundary.md`, `atlas/docs/services/NEXUS-MCP.md`.

### 2026-11-26 — add a third allowlisted MCP source: geolocation (coarsened, via Nexus MCP → Dawarich)

Category: suggestion

Atlas has approved Nova's next source (ADR-0012): the operator's personal location history. It is held by **Dawarich** (a third-party app deployed by `atlas-infrastructure`) and projected to Nova by a new **coarsened** `geolocation` module in **Nexus MCP** — the same `nexus-mcp` service and `atlas`-network pattern as the calendar source.

Nova's side, once the Nexus `geolocation` module is reachable: add `geolocation` to the data-class allowlist and mount it as a third MCP source (alongside `constellation` and `calendar`), via the existing config/allowlist mechanism — no new integration in Nova itself (it stays a thin read-only consumer; the Dawarich token lives in Nexus, not here).

Important boundary note — this is the allowlist's **first derived-only class**: the Nexus module exposes **only** coarse place/visit-level data; **precise coordinates and raw tracks never reach Nova or the cloud model** (ADR-0012 §4, §7). The coarsening is enforced upstream in Nexus, so Nova simply mounts whatever read-only tools the source offers. The permanent Vitae/photos deny is unchanged and not weakened by this.

Not actionable until the Nexus `geolocation` module exposes its endpoint (which itself waits on `atlas-infrastructure` deploying Dawarich); filed now so the dependency is visible.

Reference: `atlas/docs/adr/0012-geolocation-via-dawarich-and-coarsened-nexus-module.md`, `atlas/docs/adr/0009-nova-personal-assistant-data-boundary.md`, `atlas/docs/services/NEXUS-MCP.md`.

### 2026-11-30 — add three allowlisted MCP sources: recipes, tasks, notes (via Nexus MCP → adopted apps)

Category: suggestion — **resolved 2026-12-06 (Nova side).** Nova added `recipes`, `tasks`, and `notes` to the ADR-0009/D3 allowlist alongside `calendar`, each as a filtered per-class `McpSource` over Nexus's shared `http://nexus-mcp:8000/mcp` endpoint (`src/agent/tools.NEXUS_TOOLS` + `McpSource.allowed_tools`; see `docs/decisions.md` D7 and the `docs/CURRENT.md` 2026-12-06 changelog entry). Read-only only — no write/outbound tools added; Vitae/photos remain permanently absent. Remaining work is operator/upstream, not Nova's: minting `RECIPES_TOKEN`/`TASKS_TOKEN`/`NOTES_TOKEN` on `nexus-mcp` and the ADR-0009 amendment (flagged in `docs/CURRENT.md` Open Questions).

Atlas has approved three more daily-use sources (ADR-0013): the operator's **recipes**, **tasks**, and **notes**, each held by a third-party app deployed by `atlas-infrastructure` (recommended Mealie / Vikunja / Memos) and projected to Nova by a new read-only module in **Nexus MCP** — the same `nexus-mcp` service and `atlas`-network pattern as the calendar source. Ship in sequence: recipes → tasks → notes.

Nova's side, once each Nexus module is reachable: add the class (`recipes`, then `tasks`, then `notes`) to the data-class allowlist and mount it as an additional MCP source alongside the existing ones, via the existing config/allowlist mechanism — **no new integration in Nova itself** (it stays a thin read-only consumer; each app's token lives in Nexus, not here).

Data-posture note (ADR-0013 §6): all three are full-content read-only. `notes` is the most sensitive — Keep-style notes may hold private thoughts or secrets — and is exposed **filter-less by conscious decision**; the control is operator discipline over the notes app's contents, not code in Nova. The permanent Vitae/photos deny is unchanged and not weakened. **Read-only only** — any write to tasks/notes (e.g. "add milk to my todo") is explicitly out of scope and requires its own future ADR with human-in-the-loop confirmation (ADR-0013 §7); do not add write tools for these.

Not actionable until each Nexus module exposes its endpoint (which itself waits on `atlas-infrastructure` deploying each app); each source is actionable independently in sequence. Filed now so the dependency is visible.

Reference: `atlas/docs/adr/0013-personal-productivity-sources-via-adopted-apps.md`, `atlas/docs/adr/0009-nova-personal-assistant-data-boundary.md`, `atlas/docs/services/NEXUS-MCP.md`.

## Resolved

_None yet._

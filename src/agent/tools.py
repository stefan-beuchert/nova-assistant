"""The tools Nova may call, and the allowlist that decides which are mounted.

The `ToolRegistry` is where the ADR-0009 data-class allowlist lives in code: the
agent loop can only ever call (a) the safe built-ins defined here, and (b) tools
from MCP sources that were *explicitly configured* in `build_allowlisted_sources`.
A source's tools exist in the running process only if it is on that list — so a
denied data class (Vitae medical records, photos) is unreachable by construction,
not because the model declines to ask.

Adding a built-in that reaches a data source, a write/outbound tool, or a new MCP
source is a CLAUDE.md §1/§2 decision: stop and get explicit confirmation.
"""

import logging
from datetime import datetime, timezone

from .mcp_client import McpSource

logger = logging.getLogger(__name__)


# --- Safe built-in tools (no data source, no side effects) -------------------

def _get_current_time(_args: dict) -> str:
    return datetime.now(timezone.utc).isoformat()


BUILTIN_TOOLS = [
    {
        "name": "get_current_time",
        "description": (
            "Return the current UTC date and time in ISO 8601 format. "
            "Use this when the user asks what the current time or date is."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "_handler": _get_current_time,
    },
]


# --- The allowlist -----------------------------------------------------------

# Nexus MCP (`nexus-mcp` on the `atlas` network) is a single read-only endpoint that
# serves *several* external data classes at one URL — calendar, recipes, tasks, notes
# (ADR-0011/0013). Its tools are flat and un-prefixed (`list_events`, `list_recipes`, …).
# This map is the ADR-0009/D3 allowlist *in Nova's own code*: it pins exactly which tools
# belong to which class, so each class is mounted as its own namespaced, filtered source
# and the set of classes Nova can reach is decided here — never by whatever the shared
# endpoint happens to expose. Adding a class (or a tool to one) is a deliberate edit here;
# Nexus's discovery tool `list_sources` is intentionally omitted (Nova's allowlist, not
# Nexus's catalogue, is the authority). Vitae (medical) and photos have no Nexus module and
# must never gain one.
NEXUS_TOOLS: dict[str, set[str]] = {
    "calendar": {"list_calendars", "list_events"},
    "recipes": {"list_recipes", "get_recipe"},
    "tasks": {"list_tasks", "get_task", "list_task_projects"},
    "notes": {"list_notes", "get_note"},
}


def build_allowlisted_sources(config) -> list[McpSource]:
    """The ADR-0009 data-class allowlist: only explicitly configured sources are
    ever mounted. Constellation (contacts) and the four Nexus classes (calendar,
    recipes, tasks, notes) are the allowed read-only sources. Vitae medical records
    and photos are intentionally absent and must never be added here.
    """
    sources: list[McpSource] = []
    if getattr(config, "CONSTELLATION_MCP_URL", ""):
        sources.append(McpSource("constellation", config.CONSTELLATION_MCP_URL))
    # Nexus MCP (one URL, several classes). Setting NEXUS_MCP_URL mounts every class in
    # NEXUS_TOOLS, each as its own source filtered to just its tools and namespaced
    # <class>__<tool> (e.g. recipes__get_recipe). Calendar was the first (2026-11-25);
    # recipes/tasks/notes added 2026-12-06, both with explicit user confirmation (ADR-0013).
    if getattr(config, "NEXUS_MCP_URL", ""):
        for data_class, tools in NEXUS_TOOLS.items():
            sources.append(
                McpSource(data_class, config.NEXUS_MCP_URL, allowed_tools=tools)
            )
    return sources


def build_registry(config) -> "ToolRegistry":
    return ToolRegistry(build_allowlisted_sources(config))


# --- The registry ------------------------------------------------------------

class ToolRegistry:
    """The concrete set of tools mounted for the agent loop: built-ins plus the
    tools discovered from each allowlisted MCP source. Discovery is best-effort —
    an unreachable source is logged and simply contributes no tools."""

    def __init__(self, mcp_sources: list[McpSource] | None = None):
        self._builtin = {t["name"]: t for t in BUILTIN_TOOLS}
        self._mcp_routes: dict[str, tuple[McpSource, str]] = {}
        self._mcp_defs: list[dict] = []
        self._mounted_sources: list[str] = []

        for source in mcp_sources or []:
            try:
                defs = source.list_tools()
            except Exception as exc:
                logger.warning(
                    "MCP source %r (%s) unavailable; mounting no tools from it: %s",
                    source.name, source.url, exc,
                )
                continue
            self._mounted_sources.append(source.name)
            for d in defs:
                self._mcp_routes[d["name"]] = (source, d["_tool"])
                self._mcp_defs.append(
                    {
                        "name": d["name"],
                        "description": d["description"],
                        "input_schema": d["input_schema"],
                    }
                )
            logger.info("Mounted MCP source %r with %d tool(s)", source.name, len(defs))

    @property
    def mounted_sources(self) -> list[str]:
        return list(self._mounted_sources)

    def definitions(self) -> list[dict]:
        """Anthropic tool definitions for every mounted tool (built-ins + MCP)."""
        builtin_defs = [
            {k: v for k, v in t.items() if not k.startswith("_")}
            for t in BUILTIN_TOOLS
        ]
        return builtin_defs + self._mcp_defs

    def execute(self, name: str, args: dict | None) -> str:
        """Run a mounted tool by name; unknown names are refused, not guessed."""
        if name in self._builtin:
            try:
                return self._builtin[name]["_handler"](args or {})
            except Exception as exc:
                return f"error: {exc}"
        route = self._mcp_routes.get(name)
        if route is not None:
            source, tool = route
            try:
                return source.call_tool(tool, args or {})
            except Exception as exc:
                logger.warning("MCP tool %r failed: %s", name, exc)
                return f"error: {exc}"
        return f"error: unknown tool {name!r}"

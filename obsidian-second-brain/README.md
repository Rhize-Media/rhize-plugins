# Obsidian Second Brain

A second brain toolkit for Obsidian vaults — knowledge workflows, evidence-bound compilation,
research pipelines, connection discovery, and vault health management, backed by semantic search
(qmd), MCP server, CLI integration, and a deterministic local compiler.

## Setup

### Prerequisites

- **Obsidian** running with Local REST API plugin enabled (for MCP server)
- **`OBSIDIAN_API_KEY`** available to the MCP server — via the macOS keychain (see Connectors
  below) or as a plain exported env var
- **Obsidian CLI** (v1.12.4+) registered and on PATH
- **Defuddle** (`npm install -g defuddle`) for the web clipping skill
- **qmd** (`npm install -g @tobilu/qmd`) + **`qmd@qmd` plugin** enabled — optional, for semantic search only

### Installation

Accept the plugin when presented in chat, or install the `.plugin` file from your vault's SKILLS REPO folder. The `.mcp.json` bundled with the plugin will auto-register the Obsidian MCP server in Claude Code; Codex gets the same server from the `mcpServers` entry in `.codex-plugin/plugin.json` (see [Codex](#codex-obsidian-mcp-server) below).

Claude Code discovers commands and skills from `.claude-plugin/plugin.json`; Codex discovers the
same canonical skills from `.codex-plugin/plugin.json` and each skill's `agents/openai.yaml`.
After an install or update, start a fresh Claude Code or Codex session before verifying discovery;
an already-running host may retain the previous plugin snapshot.

## Where your data lives

This plugin writes only inside your vault. The vault is resolved by `hooks/scripts/vault_resolve.py`: `OBSIDIAN_VAULT_PATH` (`:`-separated), else vaults registered in Obsidian's config, else the legacy iCloud vault. Set `OBSIDIAN_VAULT_PATH` for one deterministic answer in both hosts. Full list across plugins: the [cross-plugin index](../START-HERE.md#where-your-data-lives); machine-readable: the [setup-artifacts inventory](../rhize-core/docs/setup-artifacts.md).

| Path | Override | Contents | Created by | Safe to delete? |
| --- | --- | --- | --- | --- |
| `<vault>/_vault-setup-log.md` | `OBSIDIAN_VAULT_PATH` | Setup log | `/obsidian-second-brain:vault-setup` | Yes |
| `<vault>/.rhize/compiled-knowledge/` | `OBSIDIAN_VAULT_PATH` | Evidence-bound compiled knowledge | `/obsidian-second-brain:vault-compile` | Yes; regenerated |

## Knowledge Workflows

The core of this plugin. These skills and commands turn your vault into an active thinking tool, not just a file store.

### Skills — Second Brain

<!-- SKILL-MAP:BEGIN -->
| Skill | Description | Topics |
| --- | --- | --- |
| `defuddle` | Pulls clean, readable text from a web page for saving into your Obsidian vault. | content-authoring, obsidian |
| `knowledge-compiler` | Compile captured Obsidian sources into cited, invalidatable knowledge-page previews and apply an exact reviewed diff. | knowledge-management, obsidian, provenance, python, security, workflow-patterns |
| `qmd-search` | Sets up and troubleshoots local semantic search over your Obsidian vault using qmd. | knowledge-management, obsidian, search |
| `second-brain` | Applies knowledge-management methods like Zettelkasten and PARA to organize your vault. | knowledge-management, obsidian, workflow-patterns |
| `vault-alignment` | Checks your Obsidian vault's health and organization against best practices. | knowledge-management, observability, obsidian |
| `vault-templates` | Provides ready-made note templates for meetings, book reviews, project briefs, and more. | content-authoring, knowledge-management, obsidian |
<!-- SKILL-MAP:END -->

### Commands — Research & Connect

| Command | Description |
|---------|-------------|
| `/vault-research <url or topic>` | Research pipeline — clip, summarize, link to vault with MOC placement and tags |
| `/vault-connect [note\|topic\|recent]` | Find and build missing links between related notes (qmd-enhanced) |
| `/vault-recall <question>` | Ask your vault a natural language question and get a synthesized answer |
| `/vault-review [daily\|weekly\|monthly]` | Periodic review — summarize activity, surface themes, plan ahead |
| `/vault-compile preview\|apply\|inspect\|status\|rebuild` | Review and maintain evidence-bound compiled knowledge |

### Commands — Capture & Daily

| Command | Description |
|---------|-------------|
| `/vault-capture <content>` | Quick-capture a note, idea, or task (auto-tagged, inbox placement) |
| `/vault-daily [read\|add\|summarize]` | Read, append to, or summarize today's daily note |
| `/vault-search <query>` | Search vault for notes, tags, or content (semantic search when qmd available) |

### Commands — Vault Health

| Command | Description |
|---------|-------------|
| `/vault-align [check\|fix\|migrate\|plugins]` | Vault health monitor — audit structure, fix orphans, bulk migrate |
| `/vault-setup [new\|existing\|resume]` | Interactive setup wizard — personalized folders, templates, dashboards, plugins, qmd |

## Evidence-bound compiled knowledge

`knowledge-compiler` separates immutable captured sources from replaceable synthesis. Its
standard-library Python engine creates private preview artifacts—a strict manifest, rendered page,
exact diff, and change brief—then applies only the named approved preview under a per-vault lock and
compare-and-swap check. Claim citations use content-hash-bound line anchors, so source edits make
dependent pages stale instead of silently rebinding them.

The config explicitly binds project, tenant, scope, operator, allowed vault/source roots, ACL,
egress, retention, and adapter policy. Preview data, source snapshots, journals, and purge tombstones
remain under a private state root. qmd export is fail-closed in this first release: the compiler
rejects `qmd_enabled: true` and marks every compiled page ineligible because an ACL-aware indexing
adapter does not yet exist. Keep compiler output and private state outside every qmd collection.
Context packs, Graphify, Neo4j, live synthesis, and scheduled mutation are also disabled.
These options are rejected by the engine, not supported switches awaiting activation. Manual
compilation supports a v2 proposal with 1–100 pages and multiple registered sources per page.
A single content-addressed review bundle contains every page diff and cited excerpt; apply preflights
all pages before one recoverable transaction. Each accepted page keeps only its own dependencies.
The v1 single-page proposal remains supported. See the [batch workflow](skills/knowledge-compiler/references/batch-workflow.md)
and [example proposal](skills/knowledge-compiler/references/batch-proposal.example.json).

`inspect` observes existing state without initialization or recovery; it reports `busy`,
`uninitialized`, or `recovery-required` rather than claiming an unhealthy transaction is clean.
`status` can recover interrupted apply/purge journals, so it is not read-only. Recovery preserves
external edits and stops pending a deliberate conflict resolution. Multi-file publication is
journaled but is not globally atomic to Obsidian readers. Generated pages begin with native YAML
Properties; a provenance callout, source links and contradiction callout support visual review.

Privacy purge is a forward-recovering transaction: it deletes compiler-owned projections,
previews, and source snapshots before committing purged index/registration status. Any interrupted
authorized purge resumes under the vault lock. Its `rawSourceRetained` receipt records whether the
canonical human source note still existed at the terminal purge boundary; the compiler itself never
deletes that source.

The canonical engine is shared by Claude Code's thin `/vault-compile` command and Codex's
`knowledge-compiler` skill metadata. Run `python3 scripts/compiled_knowledge.py --help` for the exact
CLI. `init-config` prints a disabled-by-default template; it never guesses a personal vault path.

Obsidian remains the canonical semantic source for `rhize-context-manager:memory-context`.
Memory assembly may read only an explicit, versioned, source-bound adapter result; it must not scrape
vault prose, treat a compiled page as authority over its cited sources, or write retrieval feedback
back into the vault. Neo4j is a reversible derived projection, not a replacement source of truth.

## Format Skills

Lower-level skills that auto-trigger when you're working with specific Obsidian file types or syntax. You rarely invoke these directly — they activate when needed.

| Skill | Triggers on |
|-------|-------------|
| **obsidian-markdown** | Wikilinks, embeds, callouts, frontmatter, block references, Obsidian formatting |
| **obsidian-bases** | .base files, database views, filters, formulas, summaries, task trackers |
| **json-canvas** | .canvas files, visual boards, node diagrams, mind maps |
| **obsidian-cli** | CLI commands, terminal vault operations, shell automation, cron jobs |

## Hooks

| Hook | Matcher | Behavior |
|------|---------|----------|
| **PreToolUse** | `Write\|Edit` on vault `.md` files | Emits advisory reminders about second-brain practices: `[[wikilinks]]` (not markdown links), callout syntax (`> [!type]`), frontmatter preservation, `#tags`, `tags:` array in frontmatter, and parent MOC linking |
| **PostToolUse** | `Read` on vault `.md` files | Suggests following `[[wikilinks]]`, searching tags, `/vault-connect` for related notes, and `/vault-align` for orphan detection and health checks |

> **SessionStart banner removed (2026-08-09):** the unconditional command-menu banner moved
> to [`rhize-context-manager`'s `session-disclosure.js`](../rhize-context-manager/README.md#hooks)
> — Phase 3 of the skill-map plan (`docs/skill-map.md`). It surfaces this plugin's skills only
> when a `.obsidian/` vault is detected in the repo, instead of on every session.

All hooks are scoped to the vault path — files outside the vault pass through silently. The vault
path is resolved in order: (1) the `OBSIDIAN_VAULT_PATH` env var, if set (`:`-separated for
multiple vaults); (2) vaults registered in Obsidian's own config
(`~/Library/Application Support/obsidian/obsidian.json`); (3) the legacy iCloud default
(`iCloud~md~obsidian/Documents/Obsidian Vault`), as a fallback so existing setups are unaffected.
A local-only vault, a renamed vault, or a non-iCloud sync setup now triggers the hints as long as
it's registered with Obsidian or set via the env var — commands and skills are unaffected either
way. Resolution logic lives in `hooks/scripts/vault_resolve.py`, shared by both hook scripts.
Hooks fail silently on error (3s timeout) and never block operations.

The PreToolUse and PostToolUse hooks are implemented in `hooks/scripts/vault-write-hint.py` and
`hooks/scripts/vault-read-hint.py`. They read the tool-call payload from stdin (as Claude Code
delivers it — `{"tool_name": ..., "tool_input": {...}}`) and emit advisory context via the
standard `hookSpecificOutput` contract; both are auto-wired through `hooks/hooks.json`, so no
setup step is required to use them.

## Setup Manifest

`setup/manifest.json` lists opt-in capabilities this plugin could offer beyond what's
auto-wired in `hooks/hooks.json` — read by the `/rhize-core:setup` wizard (in the `rhize-core`
plugin) so a project can pick which ones to wire into its `.claude/settings.json`. It's
currently empty: this plugin's hooks are already scoped to the vault path, advisory-only, and
auto-wired, so there's nothing here that needs to be opt-in rather than on-by-default. It does
declare a `dependencies` array (obsidian-mcp-server, Obsidian CLI, Defuddle, qmd, Python 3) that the
wizard's dependency check reads.

**Fleet setup:** `/rhize-core:setup` is what actually wires opt-in items and checks
`dependencies` for you — it requires the `rhize-core` plugin. Without it, wire an item
manually per the snippet in [rhize-core/README.md § Setup manifest
schema](../rhize-core/README.md#setup-manifest-schema).

## Connectors

### Obsidian MCP Server (bundled)

The plugin bundles an `obsidian-mcp-server` connector via `.mcp.json`. This provides read, write, search, tag management, and frontmatter operations through the Obsidian REST API.

The server connects to `https://127.0.0.1:27124` (Obsidian's local REST API). Obsidian must be running.

The version is pinned (`obsidian-mcp-server@3.6.0`), so an upstream release can't rename tools out from under the commands. That happened with 3.0.0, which renamed `obsidian_global_search`, `obsidian_read_note` and `obsidian_update_note`. To upgrade:

1. Bump the pin in `.mcp.json`.
2. Re-record `tests/obsidian-second-brain/fixtures/obsidian-mcp-server-tools.json` from a live `tools/list`.
3. Run `tests/obsidian-second-brain/test_mcp_tool_names.py`.

> **`OBSIDIAN_BASE_URL` must not end in a trailing slash.** `obsidian-mcp-server` builds every
> request by plain string concatenation (`${baseUrl}${path}`, `dist/services/obsidian/obsidian-service.js`)
> and does not normalize the base URL, so a trailing slash produces `https://127.0.0.1:27124//tags/`.
> The Local REST API answers a doubled path with `404`, and the server reports it as
> `Not found: /tags/` — the *un-doubled* path, which makes the error look like a missing
> resource rather than a malformed URL. Every endpoint is affected, not just tags.

**Credential delivery:** `.mcp.json` does not put `OBSIDIAN_API_KEY` directly in the server's
`env` block. `${VAR}` substitution in an MCP config only works when the variable happens to be
present in whatever environment Claude Code was launched from — when it's absent, Claude Code
passes the literal string `${OBSIDIAN_API_KEY}` through to the server, which then fails
authentication with a confusing 401/403 even though a valid key may already be sitting in the
macOS keychain. Instead, `.mcp.json` invokes a bundled shim:

```json
"command": "${CLAUDE_PLUGIN_ROOT}/scripts/mcp-secret-launcher.sh",
"args": ["OBSIDIAN_API_KEY", "--", "npx", "obsidian-mcp-server@3.6.0"]
```

`scripts/mcp-secret-launcher.sh` resolves `OBSIDIAN_API_KEY` in this order:
1. **macOS keychain**, via the `mcp-secret-launcher` helper (installed on PATH, or at
   `~/.local/bin/mcp-secret-launcher`) — reads the value from the login keychain at service
   `claude-code:OBSIDIAN_API_KEY` and exports it into the server's process only.
2. **Plain environment inheritance** — if `OBSIDIAN_API_KEY` is already exported in the shell
   Claude Code inherits from, the server runs with it. This is the path that makes the plugin
   work on Linux, in Claude Cowork, or on a teammate's machine without the keychain helper.
3. **Neither available** — the shim refuses to start the server and exits 78, printing a
   message naming the missing variable and both remedies below. It never launches a server it
   knows cannot authenticate.

**Supplying the key — two supported ways:**

macOS with the keychain helper installed:
```bash
security add-generic-password -a "$USER" -s "claude-code:OBSIDIAN_API_KEY" -l "OBSIDIAN_API_KEY" -U -w
```

Run it yourself in a terminal and type the value at the prompt. Never put the value on the command line, and never run it from a script or an agent shell, because a non-interactive shell stores an empty secret. The prompt truncates a value over 128 bytes: for a long value use a tool that writes through `security -i` stdin, such as `kc-put VAR` where it is installed.

Anywhere (plain env var, no keychain):
```bash
export OBSIDIAN_API_KEY=your_api_key_here
```

Get your API key from Obsidian: Settings → Community plugins → Local REST API → Copy API Key.

### Codex: Obsidian MCP server

Codex installs the same `obsidian-mcp-server@3.6.0`, but through its own manifest entry, not through
`.mcp.json`. Codex loads an installed plugin's `.mcp.json` too, but it does **not** expand
`${CLAUDE_PLUGIN_ROOT}` (or any other `${...}` variable) in `command`, `args`, `env` or `cwd`, so the
Claude entry's launcher path reaches the OS as the literal text `${CLAUDE_PLUGIN_ROOT}/scripts/...` and
the server fails to start with `No such file or directory`. `.codex-plugin/plugin.json` therefore
carries an inline `mcpServers.obsidian-mcp-server` object, which Codex uses in place of the
same-named `.mcp.json` entry:

```json
"command": "./scripts/mcp-secret-launcher.sh",
"args": ["OBSIDIAN_API_KEY", "--", "npx", "obsidian-mcp-server@3.6.0"],
"cwd": "."
```

`"cwd": "."` makes Codex run the server from the installed plugin directory, so the relative launcher
path resolves. `args` and `env` are identical to `.mcp.json`; `tests/config-lint/test_codex_mcp_parity.py`
fails if the two drift. When you bump the pin, change it in **both** files.

Two Codex-specific limits:

- **Credentials come from the macOS keychain only.** Codex passes a stripped environment to MCP servers
  (`HOME`, `PATH` and `USER` arrive; a variable you `export` in your shell does not), so the launcher's
  plain-environment fallback (step 2 above) has nothing to inherit. Store the key with the
  `security add-generic-password` command below and install the `mcp-secret-launcher` helper. On a
  machine without them, add the server by hand instead, forwarding the variable in
  `~/.codex/config.toml` (`[mcp_servers.obsidian-mcp-server]` with `env_vars = ["OBSIDIAN_API_KEY"]`).
- **A hand-configured server shadows the plugin's.** If `~/.codex/config.toml` already has an
  `[mcp_servers.obsidian-mcp-server]` block, Codex keeps that one and skips the plugin's duplicate name.
  Remove the manual block (it is usually unpinned) to use the bundled, pinned entry; `codex mcp list`
  shows which entry is active. Restart Codex afterwards; an open session keeps the old server list.

### Obsidian CLI

The Obsidian CLI (`obsidian` command, v1.12.4+) provides direct vault operations from the terminal. **Prefer CLI over raw file I/O** whenever Obsidian is running — it respects plugins, templates, and link resolution.

**Setup:**
1. Enable CLI: Obsidian → Settings → General → Command line interface → Register CLI
2. Restart your terminal so `obsidian` is on PATH
3. Verify: `obsidian --version`

**Key operations:**
```bash
obsidian read file="Note Name"              # Read note by wikilink name
obsidian create name="New Note"             # Create note
obsidian search query="keyword"             # Full-text search
obsidian properties file="Note" format=json # Read frontmatter
obsidian tags                               # List all tags
obsidian daily                              # Today's daily note
obsidian files folder=Projects format=json  # List files in folder
```

### qmd Semantic Search (optional: `qmd@qmd` plugin)

qmd adds local vector embeddings and LLM re-ranking. The CLI works without the optional
`qmd@qmd` host plugin; that plugin supplies an MCP integration. Verify any existing server uses
the approved named index before querying it. This plugin has no hard dependency on qmd and
works with scoped keyword search when qmd is unavailable.

**Setup and refresh:** use the canonical [approved indexing procedure](skills/qmd-search/references/approved-indexing.md),
also used by `qmd-search` and `/vault-setup`. It verifies the installed CLI, records an approved
note root and named index/collection, and scans files with `update` before `embed`.

Do not index the whole vault, compiler output, or `.rhize/compiled-knowledge`. Inspect existing
collection roots and update hooks before reuse; narrowing a path does not establish old indexed
content was erased. Keep cleanup separate and explicitly scoped. qmd cannot enforce compiler
ACL, freshness, retention or purge metadata.

Search, connect and recall use the approved named index and explicit collection. Confirm an
existing qmd MCP server points at that same index; enabling a plugin does not prove scope.
Fallback MCP/CLI searches retain the authorized note scope. Model downloads require network
access; local models perform inference on-device. Measure retrieval quality rather than infer
it from installation or passing static tests.

## Architecture

```
obsidian-second-brain/
├── .claude-plugin/plugin.json
├── .codex-plugin/plugin.json          # Codex discovery for the same canonical skills
├── .mcp.json                          # Obsidian MCP server connector (via mcp-secret-launcher.sh)
├── scripts/
│   ├── compiled_knowledge.py          # Deterministic preview/apply/status/rebuild engine
│   └── mcp-secret-launcher.sh         # Resolves OBSIDIAN_API_KEY (keychain, then env fallback)
├── schemas/
│   └── compiled-knowledge-manifest-v1.schema.json
├── commands/                          # 10 slash commands
│   ├── vault-research.md              # Research pipeline
│   ├── vault-connect.md               # Connection discovery
│   ├── vault-recall.md                # Natural language recall
│   ├── vault-review.md                # Periodic review
│   ├── vault-capture.md               # Quick capture
│   ├── vault-daily.md                 # Daily notes
│   ├── vault-search.md                # Search
│   ├── vault-align.md                 # Vault health
│   ├── vault-compile.md               # Thin evidence-bound compiler adapter
│   └── vault-setup.md                 # Setup wizard
├── skills/
│   ├── second-brain/                  # PKM methodology
│   ├── vault-templates/               # Note archetypes
│   ├── vault-alignment/               # Health monitoring
│   ├── knowledge-compiler/            # Canonical Claude Code/Codex compilation contract
│   ├── qmd-search/                    # Semantic search config
│   ├── defuddle/                      # Web clipping
│   ├── obsidian-markdown/             # Markdown syntax
│   ├── obsidian-bases/                # Bases databases
│   ├── json-canvas/                   # Canvas files
│   └── obsidian-cli/                  # + references/cli-commands.md
├── hooks/
│   ├── hooks.json                     # SessionStart + PreToolUse + PostToolUse
│   └── scripts/
│       ├── vault-write-hint.py        # PreToolUse Write|Edit implementation
│       ├── vault-read-hint.py         # PostToolUse Read implementation
│       └── vault_resolve.py           # Shared vault-path resolution (env var → obsidian.json → iCloud)
├── setup/
│   └── manifest.json                  # Opt-in capabilities for /rhize-core:setup (currently empty)
└── README.md
```

Tests live at the repo root, not under this plugin: `tests/obsidian-second-brain/test_compiled_knowledge.py`
(policy, CAS, recovery, purge, parity fixtures) and `tests/obsidian-second-brain/test_vault_resolve.py`
(vault-path resolution + hook-script integration tests).

## Sources

- [Official Obsidian CLI docs](https://help.obsidian.md/cli)
- [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) (MIT License)
- [JSON Canvas Spec](https://jsoncanvas.org)
- [qmd — local-first search engine](https://github.com/tobi/qmd)

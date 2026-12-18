# Mistral Vibe plugin support

- **Author:** [@anl](https://github.com/anl)
- **Status:** Proposal. Maintainer scope approval and design review pending.
- **Date:** 2026-12-17

## Problem statement

Mistral Vibe (CLI, Desktop, and ACP editors) discovers plugins in
`~/.vibe/plugins/` and trusted-project `.vibe/plugins/` directories. A plugin
root is one subdirectory of a plugins root, and Vibe reads exactly one
manifest there: a native Agent Plugins 1.0 manifest (`plugin.json` with the
`https://agent-plugins.org/schemas/1.0.0/plugin.schema.json` `$schema`) or, as
a fallback, a foreign marker such as `.claude-plugin/plugin.json`.

The repository root already carries a portable `plugin.json` whose `$schema`
key is deliberately omitted for omp (see [Manifests](../harnesses.md#manifests)),
so a repository-root install adapts as a Claude Code plugin: skills load, but
Vibe imports no subagents from foreign formats. Goldfish review, the core
workflow, stops without fresh-context subagents.

Native Vibe plugins are the only way to ship subagents. Native plugins must
keep every component — skills included — inside the plugin root: Vibe rejects
a skill whose `SKILL.md` resolves outside the root, so canonical `skills/`
cannot be symlinked into a nested package. A native package therefore needs a
self-contained runtime bundle.

This specification defines a native Vibe plugin package at
`.vibe/plugins/egm/` that a release script generates from the canonical
`skills/`, `agents/`, and `resources/` trees, with generated subagent
definitions read from the same personas. No harness gets hand-maintained fork
text; a unit test fails when the bundle drifts from its sources.

## Scope

### Goals

- Install the whole EGM runtime as one native Vibe plugin:
  skills, personas, standards, guides, and ten subagent definitions.
- Register the eight reviewer personas, the synthesizer, and the bootstrap
  orchestrator as named Vibe subagents (`egm:<name>`), generated verbatim
  from `agents/*.md` with read-only tool projections for reviewers.
- Route Vibe sessions to a Vibe guide through the shared skill preflight
  paragraph, the same mechanism Codex and Claude Code use.
- Verify bundle fidelity, manifest metadata, and subagent generation offline
  in `tests/unit/test_vibe_adapter.py`.

### Non-goals

- Claiming verified Vibe support before `/egm-brainstorm`, `/egm-draft`, and
  `/egm-review` run end to end on a Vibe CLI install.
- Adding Vibe commands to the README, website install page, or home-page
  quickstarts; the common quickstart stays the union of the three verified
  hosts until Vibe passes live verification.
- Forking skill or persona text by hand; the bundle is generated and
  drift-checked.
- Publishing to a Vibe marketplace or plugin registry.
- Verified read-only shell enforcement on native Windows, whose shell tools
  (`git_bash`, `powershell`) do not read the POSIX bash allowlist (see
  [Reviewer tool projection](#reviewer-tool-projection)).

## Existing components and ownership

All canonical behavior stays in `skills/`, `agents/`, `resources/`, and
`docs/` at the repository root. See [harnesses](../harnesses.md) and
[TESTING](../../TESTING.md). The Vibe adapter contributor maintains
`.vibe/plugins/egm/`, `scripts/sync_vibe.py`, `docs/vibe.md`, the Vibe rows in
`docs/harnesses.md`, and the offline tests. A maintainer approves the scope
and decides whether live evidence justifies a support claim.

## Architecture

### Package layout

```
.vibe/plugins/egm/
  plugin.json                  # Agent Plugins 1.0 native manifest
  skills/<skill>/…             # generated copy of skills/<skill>/…
  agents/<persona>.md          # generated copy of agents/*.md
  resources/…                  # generated copy of resources/
  docs/{vibe,claude,codex,harnesses}.md   # generated copies of routed guides
  ai.mistral.vibe/
    agents/<name>.toml         # generated subagent definitions
```

`plugin.json` mirrors the root manifest identity (`name`, `version`,
`description`, `author`, `homepage`, `repository`, `license`) and adds the
`ai.mistral.vibe` extension (`schemaVersion: 1`). The Vibe CLI derives the
`egm` tool namespace from the plugin name, so subagents register as
`egm:<file-stem>`. The manifest joins `HOST_MANIFESTS` in
`scripts/prepare_release.py` so releases version it with the other hosts.

### Bundle generation

`scripts/sync_vibe.py` regenerates the bundle:

1. Copy `skills/` into the package byte for byte, after the canonical skills
   gain their Vibe preflight line (below).
2. Copy `agents/*.md` and `resources/` byte for byte.
3. Copy the guides the skills and preflights route to: `docs/vibe.md`,
   `docs/claude.md`, `docs/codex.md`, and `docs/harnesses.md`.
4. Write one subagent TOML per persona in `agents/`, kebab-case file stem,
   `instructions` composed of a fixed Vibe preamble and the persona body
   (frontmatter stripped) verbatim.

The bundle is checked in so `git clone` installs work without running scripts
(`git clone … && ln -s …/.vibe/plugins/egm ~/.vibe/plugins/egm/egm` or an
equivalent copy). `tests/unit/test_vibe_adapter.py` regenerates the bundle in
a temporary tree and fails on any drift, so edits to canonical text cannot
silently stale the package.

### Skill preflight

Each canonical `skills/*/SKILL.md` preflight paragraph gains one line:

```markdown
In Mistral Vibe, read `../../docs/vibe.md` first.
```

Skill-relative `../../` resolves to the package root in the bundle and to the
repository root for hosts whose plugin root is the repository, matching the
existing Codex line's style. `docs/vibe.md` tells Vibe sessions how to resolve
plugin-root assets (`agents/`, `resources/`, `docs/`) from the announced skill
base directory and to pass spawned reviewers absolute paths.

### Subagent generation

Each TOML sets `schemaVersion = 1`, `agentType = "subagent"`, `safety`, a
`displayName`, the canonical frontmatter `description` (at most 300
characters), and `instructions` (preamble plus persona body, well under the
65,536-character limit).

#### Reviewer tool projection

The eight reviewers project Claude's `Read, Grep, Glob` adapter onto Vibe
tools: `disabledTools = ["write_file", "edit"]` removes file writes, and a
`[tools.bash]` allowlist of read-only search commands (`rg`, `grep`, `ls`,
`find`, `cat`, `head`, `tail`, `wc`, `diff`, `git log`, `git diff`,
`git show`, `git status`) lets review searches run without prompts while
everything else falls back to the session's approval policy. Vibe has no
`grep` tool, so shell search is required. On native Windows the shell tools
ignore the POSIX allowlist; reviewers there keep the write-tool removal but
not the shell restriction, recorded as a known limit until verified.

The synthesizer mirrors its Claude adapter: file reads and writes plus
subagent spawning, no edit tool, and the preamble's write-only-the-report
rule. The bootstrap orchestrator keeps the session's default tools, matching
its broad Claude projection.

## Install

```sh
git clone https://github.com/google/elephant-goldfish-model.git
mkdir -p ~/.vibe/plugins
ln -s "$PWD/elephant-goldfish-model/.vibe/plugins/egm" ~/.vibe/plugins/egm
```

Vibe resolves the plugin root through the symlink, and every component is a
regular file inside it. A copy of the package directory works identically.
Project-scope users can link the package into their project's
`.vibe/plugins/` instead; project scope requires a trusted folder. Run
`/reload-plugins` in Vibe after installing or updating.

## Verification plan

1. Offline: `tests/unit/test_vibe_adapter.py` (bundle fidelity, manifest
   metadata, subagent generation, tool projection) and the existing packaging
   tests with `HOST_MANIFESTS` extended.
2. Live: install into `~/.vibe/plugins/`, start `vibe`, confirm the nine
   skills appear in the slash menu and `egm:*` subagents are listed, then run
   `/egm-brainstorm`, `/egm-draft`, and `/egm-review` end to end and record
   install, workflow, parent-turn isolation, and instruction-file exclusion
   results in the harness test record per
   [Contributing Support for New Harnesses](../harnesses.md#contributing-support-for-new-harnesses).

Live evidence lands in the implementation pull request's Verification
section; this design establishes no support claim.

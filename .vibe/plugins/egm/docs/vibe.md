<!--
Copyright 2026 Google LLC.
SPDX-License-Identifier: Apache-2.0
-->

# Mistral Vibe integration

Mistral Vibe loads EGM as a native Agent Plugins 1.0 plugin from
`.vibe/plugins/egm/`. The package is generated from the canonical `skills/`,
`agents/`, and `resources/` trees by `scripts/sync_vibe.py`; never edit files
inside `.vibe/plugins/egm/` by hand. All nine skills and all ten personas
(eight reviewers, the synthesizer, and the bootstrap orchestrator) register as
named Vibe subagents.

A fresh Vibe session doesn't read this file unless the skill preflight points
here, which the shared skills do.

## Install and locate the plugin

Install from a local clone (a marketplace listing is not available yet):

```sh
git clone https://github.com/google/elephant-goldfish-model.git
mkdir -p ~/.vibe/plugins
ln -s "$PWD/elephant-goldfish-model/.vibe/plugins/egm" ~/.vibe/plugins/egm
```

A copy of the `.vibe/plugins/egm/` directory works identically. Project-scope
users can link or copy the package into `<project>/.vibe/plugins/egm/`
instead; project scope requires a trusted folder. Run `/reload-plugins` after
installing or updating, and start a fresh session. Confirm with `/plugins`
that `egm` loaded in the native Agent Plugins format and that its skills
appear in the slash menu as `egm:*`.

Install the whole package. A skill-only copy breaks EGM, because the skills
read `agents/` and `resources/` at run time.

### Plugin-root resolution

Vibe announces each skill's base directory when it loads. From
`<plugin-root>/skills/<skill>/SKILL.md`, the plugin root is two parent
directories above that base directory. Resolve bundled `agents/`,
`resources/`, and `docs/` paths against that root, and pass spawned reviewers
absolute paths. Never substitute similarly named files in the user's project
for bundled personas or standards. The `${CLAUDE_PLUGIN_ROOT}` placeholders in
shared skill text are unexpanded text in Vibe; apply the plugin root above in
their place.

## Fresh-context reviewers

The package's `ai.mistral.vibe/agents/*.toml` files register the ten personas
as named subagents. The subagent name is the persona's file stem in
kebab-case:

| Canonical persona | Vibe subagent |
| --- | --- |
| `agents/design_critic.md` | `egm:design-critic` |
| `agents/codebase_details.md` | `egm:codebase-details` |
| `agents/comprehension.md` | `egm:comprehension` |
| `agents/implementation_readiness.md` | `egm:implementation-readiness` |
| `agents/inventive_catalyst.md` | `egm:inventive-catalyst` |
| `agents/structural.md` | `egm:structural` |
| `agents/style.md` | `egm:style` |
| `agents/zoom_out.md` | `egm:zoom-out` |
| `agents/synthesizer.md` | `egm:synthesizer` |
| `agents/bootstrap_orchestrator.md` | `egm:bootstrap-orchestrator` |

Each subagent's instructions embed its canonical persona verbatim, so a
spawned reviewer needs no persona-file read. The eight reviewers drop
`write_file` and `edit` and restrict the shell to a read-only search
allowlist (`rg`, `grep`, `ls`, `find`, `cat`, `head`, `tail`, `wc`, `diff`,
`git log`, `git diff`, `git show`, `git status`); every other command follows
the session's approval policy. The synthesizer keeps file writes and subagent
spawning but no edit tool, and the bootstrap orchestrator keeps the session's
default tools.

Known limits, pending live verification on each platform:

- On native Windows, Vibe's shell tools (`git_bash`, `powershell`) do not read
  the POSIX bash allowlist, so reviewer shells fall back to the session's
  approval policy there. The write-tool removal still applies.
- Vibe subagents inherit the session's approval policy; under
  `--auto-approve` a reviewer's allowlisted bypasses are moot but its removed
  write tools stay refused.

If named spawning fails, use the general-purpose fallback: spawn a subagent
without a named type and have it read the persona file at the absolute
plugin-root path first. If no subagent tool exists, stop: a review in the
same context is not a Goldfish review.

## Artifact directory

Skills write reports to the working directory, or to the folder an
`EGM artifact directory:` line names (see the
[artifact directory guide](harnesses.md#artifact-directory)). Name the folder
in your prompt or in an `AGENTS.md` the session loads.

## Status

Not verified yet. `/egm-brainstorm`, `/egm-draft`, and `/egm-review` have not
run end to end on a Vibe install; see the
[harness test record](https://github.com/google/elephant-goldfish-model/blob/main/TESTING.md#harness-test-record)
for recorded runs and the
[install guide](harnesses.md#install) for the current support table.

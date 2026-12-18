# Copyright 2026 Google LLC.
# SPDX-License-Identifier: Apache-2.0

"""Offline checks for the generated Mistral Vibe plugin package."""

import json
from pathlib import Path
import re
import runpy

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / ".vibe" / "plugins" / "egm"
SYNC = runpy.run_path(str(ROOT / "scripts/sync_vibe.py"))

NATIVE_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
VIBE_PREFLIGHT = "In Mistral Vibe, read `../../docs/vibe.md` first."
ORCHESTRATOR_STEMS = ("synthesizer", "bootstrap-orchestrator")


def frontmatter(path: Path) -> dict:
  return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


def agent_lines(stem: str) -> list[str]:
  text = (PACKAGE / "ai.mistral.vibe" / "agents" / f"{stem}.toml").read_text(
      encoding="utf-8")
  return text.splitlines()


def test_vibe_package_matches_canonical_sources() -> None:
  """The committed bundle is exactly what scripts/sync_vibe.py generates."""
  assert SYNC["check"]() == []


def test_vibe_manifest_is_native_and_matches_root(monkeypatch) -> None:
  monkeypatch.syspath_prepend(str(ROOT / "scripts"))
  release = runpy.run_path(str(ROOT / "scripts/prepare_release.py"))
  manifest = json.loads((PACKAGE / "plugin.json").read_text(encoding="utf-8"))
  canonical = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
  assert manifest["$schema"] == NATIVE_SCHEMA
  for field in ("name", "version", "description", "author", "homepage",
                "repository", "license"):
    assert manifest[field] == canonical[field], f"{field} drift"
  extension = manifest["extensions"]["ai.mistral.vibe"]
  assert extension["schemaVersion"] == 1
  assert extension["displayName"] == canonical["displayName"]
  assert ".vibe/plugins/egm/plugin.json" in release["HOST_MANIFESTS"]


def test_vibe_subagents_cover_every_persona() -> None:
  personas = sorted((ROOT / "agents").glob("*.md"))
  assert personas
  for persona in personas:
    stem = SYNC["kebab_stem"](persona)
    path = PACKAGE / "ai.mistral.vibe" / "agents" / f"{stem}.toml"
    assert re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", stem), stem
    assert path.is_file(), persona.name
    text = path.read_text(encoding="utf-8")
    fields = frontmatter(persona)
    assert f"description = {json.dumps(fields['description'], ensure_ascii=False)}" in text
    body = SYNC["persona_body"](persona.read_text(encoding="utf-8"))
    instructions = json.loads(
        re.search(r"instructions = (.+)", text).group(1))
    assert body in instructions, (
        f"{stem}: instructions do not embed the canonical persona verbatim")
    assert len(instructions) <= 65_536


@pytest.mark.parametrize("stem", ORCHESTRATOR_STEMS)
def test_vibe_orchestrators_keep_session_tools(stem: str) -> None:
  text = "\n".join(agent_lines(stem))
  assert 'safety = "neutral"' in text
  assert "disabled_tools" not in text
  assert "[tools.bash]" not in text


def test_vibe_reviewers_are_read_only() -> None:
  reviewers = [
      persona for persona in sorted((ROOT / "agents").glob("*.md"))
      if SYNC["kebab_stem"](persona) not in ORCHESTRATOR_STEMS
  ]
  assert len(reviewers) == 8
  for persona in reviewers:
    lines = agent_lines(SYNC["kebab_stem"](persona))
    text = "\n".join(lines)
    assert 'safety = "safe"' in text
    assert 'disabled_tools = ["write_file", "edit"]' in text
    allowlist = json.loads(re.search(r"allowlist = (\[.+\])$", text).group(1))
    assert allowlist == list(SYNC["REVIEWER_SHELL_ALLOWLIST"])


def test_skills_route_vibe_sessions_to_the_guide() -> None:
  canonical = sorted((ROOT / "skills").glob("*/SKILL.md"))
  assert len(canonical) == 9
  for skill in canonical:
    text = skill.read_text(encoding="utf-8")
    assert VIBE_PREFLIGHT in text, skill.parent.name
    bundled = PACKAGE / "skills" / skill.parent.name / "SKILL.md"
    assert bundled.read_bytes() == skill.read_bytes()


def test_vibe_guide_is_bundled_and_documented() -> None:
  assert (ROOT / "docs/vibe.md").is_file()
  assert ((PACKAGE / "docs/vibe.md").read_bytes()
          == (ROOT / "docs/vibe.md").read_bytes())
  guide = " ".join((ROOT / "docs/vibe.md").read_text(encoding="utf-8").split())
  assert "EGM artifact directory:" in guide
  assert "egm:design-critic" in guide

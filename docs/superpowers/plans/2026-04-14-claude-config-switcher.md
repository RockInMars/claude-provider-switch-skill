# Claude Config Switcher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a `claude-config-switcher` skill that can list and switch provider profiles and plugin groups for the current project while preserving unrelated Claude settings.

**Architecture:** The skill will combine a small `SKILL.md` prompt layer with deterministic Python helper scripts. Project and global registries are resolved with project precedence, selected values are rendered into `.claude/settings.local.json`, and only skill-owned fields are updated.

**Tech Stack:** Claude Code skill (`SKILL.md`), Python 3 scripts, JSON config files, git

---

## Planned file structure

### New files
- `SKILL.md` — skill metadata, trigger description, user intent mapping, and script invocation rules.
- `scripts/common.py` — shared JSON loading, path resolution, merge/replace rules, and formatting helpers.
- `scripts/show_current.py` — read `.claude/settings.local.json` and summarize current state.
- `scripts/list_profiles.py` — read and resolve project/global provider registries.
- `scripts/list_plugin_groups.py` — read and resolve project/global plugin-group registries.
- `scripts/apply_config.py` — resolve requested profile/group and partially update `.claude/settings.local.json`.
- `references/schema.md` — concise schema reference for profile/group/settings fields used by the skill.
- `references/examples.md` — sample user prompts and expected operations.
- `evals/evals.json` — realistic skill test prompts for later evaluation.

### Existing files to modify
- `.claude/settings.local.json` — only during manual testing of the helper scripts; no permanent structural change should be planned beyond skill-owned fields.
- `docs/superpowers/specs/2026-04-14-claude-config-switcher-design.md` — reference only, no further edits expected unless implementation exposes a spec bug.

### Ownership boundaries
- `SKILL.md` decides **what operation** the user is asking for.
- `scripts/*.py` decide **how config is read, resolved, validated, and written**.
- `scripts/apply_config.py` is the only script allowed to mutate `.claude/settings.local.json`.
- `scripts/common.py` owns all shared rules so list/show/apply stay consistent.

---

### Task 1: Scaffold the skill package structure

**Files:**
- Create: `SKILL.md`
- Create: `scripts/common.py`
- Create: `references/schema.md`
- Create: `references/examples.md`
- Create: `evals/evals.json`

- [ ] **Step 1: Create the empty directory structure and placeholder files**

Create these paths:

```text
SKILL.md
scripts/common.py
references/schema.md
references/examples.md
evals/evals.json
```

- [ ] **Step 2: Write the failing structural smoke check**

Create a lightweight verification command expectation in the task notes:

```bash
python - <<'PY'
from pathlib import Path
required = [
    Path('SKILL.md'),
    Path('scripts/common.py'),
    Path('references/schema.md'),
    Path('references/examples.md'),
    Path('evals/evals.json'),
]
missing = [str(p) for p in required if not p.exists()]
assert not missing, missing
print('OK')
PY
```

Expected before creation: FAIL with missing paths.

- [ ] **Step 3: Create the minimal files**

Use minimal placeholder contents:

```markdown
---
name: claude-config-switcher
description: Switch Claude project provider profiles and plugin groups. Use this whenever the user wants to switch provider URLs, API tokens, model versions, plugin groups, or inspect the current Claude project configuration.
---

Draft skill body.
```

```python
# shared helpers will live here
```

```json
{
  "skill_name": "claude-config-switcher",
  "evals": []
}
```

- [ ] **Step 4: Run the smoke check again**

Run:

```bash
python - <<'PY'
from pathlib import Path
required = [
    Path('SKILL.md'),
    Path('scripts/common.py'),
    Path('references/schema.md'),
    Path('references/examples.md'),
    Path('evals/evals.json'),
]
missing = [str(p) for p in required if not p.exists()]
assert not missing, missing
print('OK')
PY
```

Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add SKILL.md scripts/common.py references/schema.md references/examples.md evals/evals.json
git commit -m "feat: scaffold claude config switcher skill"
```

---

### Task 2: Implement shared path, registry, and formatting helpers

**Files:**
- Modify: `scripts/common.py`
- Test: `scripts/common.py` via inline Python assertions

- [ ] **Step 1: Write the failing helper tests**

Append executable self-checks or prepare inline assertions for these functions:

```python
from pathlib import Path
from scripts.common import dedupe_keep_order, merge_named_entries

assert dedupe_keep_order(['a', 'b', 'a']) == ['a', 'b']
merged = merge_named_entries(
    {'x': {'label': 'global'}},
    {'x': {'label': 'project'}, 'y': {'label': 'project-only'}},
)
assert merged['x']['label'] == 'project'
assert merged['y']['label'] == 'project-only'
```

Expected before implementation: FAIL on import or missing functions.

- [ ] **Step 2: Implement minimal helper functions**

Implement in `scripts/common.py`:

```python
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PROJECT_CLAUDE_DIR = Path('.claude')
PROFILE_FILE_NAME = 'provider-profiles.json'
PLUGIN_FILE_NAME = 'plugin-groups.json'
SETTINGS_FILE_NAME = 'settings.local.json'
SKILL_NAME = 'claude-config-switcher'


def project_claude_dir(project_dir: Path) -> Path:
    return project_dir / PROJECT_CLAUDE_DIR


def user_claude_dir() -> Path:
    return Path.home() / '.claude'


def load_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return ordered


def merge_named_entries(global_entries: dict[str, Any], project_entries: dict[str, Any]) -> dict[str, Any]:
    merged = dict(global_entries)
    merged.update(project_entries)
    return merged
```

- [ ] **Step 3: Add shared higher-level helpers**

Add functions for:
- locating registry files
- loading project/global profile registries
- loading project/global plugin registries
- returning merged entries plus source labels (`project` or `global`)
- reading environment variables by name

- [ ] **Step 4: Run the helper assertions**

Run:

```bash
python - <<'PY'
from scripts.common import dedupe_keep_order, merge_named_entries
assert dedupe_keep_order(['a', 'b', 'a']) == ['a', 'b']
merged = merge_named_entries(
    {'x': {'label': 'global'}},
    {'x': {'label': 'project'}, 'y': {'label': 'project-only'}},
)
assert merged['x']['label'] == 'project'
assert merged['y']['label'] == 'project-only'
print('OK')
PY
```

Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add scripts/common.py
git commit -m "feat: add shared config switcher helpers"
```

---

### Task 3: Implement current-state inspection

**Files:**
- Create: `scripts/show_current.py`
- Modify: `scripts/common.py`
- Test: `scripts/show_current.py`

- [ ] **Step 1: Write the failing current-state test**

Prepare a temporary `.claude/settings.local.json` fixture and run:

```bash
python scripts/show_current.py --project-dir .
```

Expected before implementation: FAIL because the script does not exist.

- [ ] **Step 2: Implement minimal current-state reader**

In `scripts/show_current.py`, implement logic equivalent to:

```python
from __future__ import annotations

import argparse
from pathlib import Path
from scripts.common import load_current_settings_summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', default='.')
    args = parser.parse_args()
    summary = load_current_settings_summary(Path(args.project_dir))
    print(summary)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
```

- [ ] **Step 3: Implement summary formatting in `scripts/common.py`**

Add a helper that returns a stable dictionary with:
- `activeProfile`
- `activePluginGroup`
- `providerSource`
- `pluginGroupSource`
- `model`
- `enabledPlugins`
- `managedEnvOverrideKeys`

- [ ] **Step 4: Run the script against a known fixture**

Run:

```bash
python scripts/show_current.py --project-dir .
```

Expected: printed JSON-like summary containing active names and owned-field values.

- [ ] **Step 5: Commit**

```bash
git add scripts/show_current.py scripts/common.py
git commit -m "feat: add current claude config inspection"
```

---

### Task 4: Implement provider-profile listing

**Files:**
- Create: `scripts/list_profiles.py`
- Modify: `scripts/common.py`
- Test: `scripts/list_profiles.py`

- [ ] **Step 1: Write the failing list-profiles test**

Create project/global fixture registries and run:

```bash
python scripts/list_profiles.py --project-dir .
```

Expected before implementation: FAIL because the script does not exist.

- [ ] **Step 2: Implement minimal list-profiles script**

Structure:

```python
from __future__ import annotations

import argparse
from pathlib import Path
from scripts.common import list_resolved_profiles


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', default='.')
    args = parser.parse_args()
    for item in list_resolved_profiles(Path(args.project_dir)):
        print(item)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
```

- [ ] **Step 3: Implement profile resolution rules in `scripts/common.py`**

Return a stable list of dictionaries containing:
- `name`
- `label`
- `source`
- `baseUrl`
- `models`

Apply project-over-global replacement semantics.

- [ ] **Step 4: Run the listing script**

Run:

```bash
python scripts/list_profiles.py --project-dir .
```

Expected: profile list with correct source labels and project-preferred values.

- [ ] **Step 5: Commit**

```bash
git add scripts/list_profiles.py scripts/common.py
git commit -m "feat: add provider profile listing"
```

---

### Task 5: Implement plugin-group listing

**Files:**
- Create: `scripts/list_plugin_groups.py`
- Modify: `scripts/common.py`
- Test: `scripts/list_plugin_groups.py`

- [ ] **Step 1: Write the failing list-groups test**

Create project/global fixture registries and run:

```bash
python scripts/list_plugin_groups.py --project-dir .
```

Expected before implementation: FAIL because the script does not exist.

- [ ] **Step 2: Implement minimal list-groups script**

Structure:

```python
from __future__ import annotations

import argparse
from pathlib import Path
from scripts.common import list_resolved_plugin_groups


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', default='.')
    args = parser.parse_args()
    for item in list_resolved_plugin_groups(Path(args.project_dir)):
        print(item)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
```

- [ ] **Step 3: Implement plugin-group resolution in `scripts/common.py`**

Return a stable list of dictionaries containing:
- `name`
- `label`
- `source`
- `plugins`
- `pluginCount`

Ensure plugin lists are deduped while preserving order.

- [ ] **Step 4: Run the listing script**

Run:

```bash
python scripts/list_plugin_groups.py --project-dir .
```

Expected: plugin-group list with correct source labels and deduped plugin order.

- [ ] **Step 5: Commit**

```bash
git add scripts/list_plugin_groups.py scripts/common.py
git commit -m "feat: add plugin group listing"
```

---

### Task 6: Implement config application and partial write-back

**Files:**
- Create: `scripts/apply_config.py`
- Modify: `scripts/common.py`
- Test: `scripts/apply_config.py`

- [ ] **Step 1: Write failing apply-config scenarios**

Cover these cases with inline test commands or fixture-backed assertions:

```bash
python scripts/apply_config.py --project-dir . --profile proxy-work --plugin-group coding
python scripts/apply_config.py --project-dir . --profile proxy-work
python scripts/apply_config.py --project-dir . --plugin-group coding
```

Expected before implementation: FAIL because the script does not exist.

- [ ] **Step 2: Implement profile resolution and token selection**

Add common-layer helpers that:
- fetch one resolved profile by name
- fetch one resolved plugin group by name
- choose token from `tokenEnv` first, then `token`
- return a structured error if neither exists

- [ ] **Step 3: Implement settings mutation rules**

Write the minimal `apply_config.py` flow:

```python
from __future__ import annotations

import argparse
from pathlib import Path
from scripts.common import apply_selection


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', default='.')
    parser.add_argument('--profile')
    parser.add_argument('--plugin-group')
    args = parser.parse_args()
    result = apply_selection(
        project_dir=Path(args.project_dir),
        requested_profile=args.profile,
        requested_plugin_group=args.plugin_group,
    )
    print(result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
```

`apply_selection(...)` must:
- create `.claude/settings.local.json` if missing by starting from `{}`
- preserve unknown top-level fields and unknown env keys
- set `model = models.default`
- set `env.ANTHROPIC_DEFAULT_MODEL = models.default`
- update other owned model env keys
- replace `enabledPlugins` as a whole
- set `managedEnvOverrideKeys`
- remove stale previously managed env override keys
- update `generatedBySkill` and `generatedAt`

- [ ] **Step 4: Verify all apply scenarios**

Run the three commands again and inspect `.claude/settings.local.json`.

Expected:
- both-dimension switch writes all owned fields
- profile-only switch preserves current plugin group
- plugin-only switch preserves current profile
- stale managed env override keys are removed
- unrelated `permissions` remain unchanged

- [ ] **Step 5: Commit**

```bash
git add scripts/apply_config.py scripts/common.py
git commit -m "feat: apply claude config selections"
```

---

### Task 7: Implement skill prompt behavior

**Files:**
- Modify: `SKILL.md`
- Modify: `references/schema.md`
- Modify: `references/examples.md`

- [ ] **Step 1: Write the failing behavior checklist**

Before editing `SKILL.md`, define these required behaviors:
- triggers on switching provider/profile, model version, plugin group, or current-state inspection
- calls `show_current.py` for status queries
- calls `list_profiles.py` or `list_plugin_groups.py` for list queries
- calls `apply_config.py` for switch operations
- summarizes change results clearly in Chinese

Expected before implementation: checklist not yet satisfied.

- [ ] **Step 2: Write the final `SKILL.md`**

Include:
- frontmatter with pushy trigger description
- intent mapping table
- exact script call guidance
- result summary format
- safety guidance for missing state and token failures

- [ ] **Step 3: Write concise references**

In `references/schema.md`, document:
- registry schema
- owned fields
- replacement semantics
- `managedEnvOverrideKeys`

In `references/examples.md`, add 6-8 example prompts for:
- show current
- list profiles
- list plugin groups
- switch profile only
- switch plugin group only
- switch both

- [ ] **Step 4: Review the skill text against the checklist**

Read `SKILL.md`, `references/schema.md`, and `references/examples.md` and confirm every checklist item is covered explicitly.

- [ ] **Step 5: Commit**

```bash
git add SKILL.md references/schema.md references/examples.md
git commit -m "feat: define claude config switcher skill behavior"
```

---

### Task 8: Add eval prompts and manual verification guidance

**Files:**
- Modify: `evals/evals.json`
- Modify: `references/examples.md`

- [ ] **Step 1: Write the failing eval completeness check**

Set this requirement:
- at least 4 realistic prompts
- must cover current-state query, profile switch, plugin-group switch, and combined switch

Expected before implementation: eval file is empty.

- [ ] **Step 2: Fill `evals/evals.json` with realistic prompts**

Use this structure:

```json
{
  "skill_name": "claude-config-switcher",
  "evals": [
    {
      "id": 1,
      "prompt": "列出当前项目可用的 provider profiles，并告诉我现在正在用哪个。",
      "expected_output": "Shows merged profiles and identifies the active profile.",
      "files": []
    }
  ]
}
```

Add at least 4 evals.

- [ ] **Step 3: Add manual verification notes**

Append to `references/examples.md` a short section with manual verification examples, including exact commands:

```bash
python scripts/show_current.py --project-dir .
python scripts/list_profiles.py --project-dir .
python scripts/list_plugin_groups.py --project-dir .
python scripts/apply_config.py --project-dir . --profile proxy-work --plugin-group coding
```

- [ ] **Step 4: Verify eval coverage**

Read `evals/evals.json` and confirm the four core scenarios are represented.

- [ ] **Step 5: Commit**

```bash
git add evals/evals.json references/examples.md
git commit -m "test: add eval prompts for config switcher skill"
```

---

### Task 9: Run end-to-end manual verification

**Files:**
- Modify: `.claude/settings.local.json` (test only, expected working-tree change)
- Test: all scripts and skill behavior

- [ ] **Step 1: Prepare fixture registries**

Create minimal project-level `.claude/provider-profiles.json` and `.claude/plugin-groups.json` with at least two profiles and two groups.

- [ ] **Step 2: Verify current-state and listing commands**

Run:

```bash
python scripts/show_current.py --project-dir .
python scripts/list_profiles.py --project-dir .
python scripts/list_plugin_groups.py --project-dir .
```

Expected:
- readable summaries
- correct project/global source reporting
- deduped plugin lists

- [ ] **Step 3: Verify both-dimension switch**

Run:

```bash
python scripts/apply_config.py --project-dir . --profile proxy-work --plugin-group coding
```

Expected:
- `.claude/settings.local.json` contains updated owned fields
- unrelated fields remain intact

- [ ] **Step 4: Verify one-dimensional switches**

Run:

```bash
python scripts/apply_config.py --project-dir . --profile openai-default
python scripts/apply_config.py --project-dir . --plugin-group review
```

Expected:
- each command preserves the other active dimension
- stale managed env override keys are removed correctly

- [ ] **Step 5: Commit**

```bash
git add .claude/settings.local.json .claude/provider-profiles.json .claude/plugin-groups.json scripts/*.py SKILL.md references/*.md evals/evals.json
git commit -m "test: verify claude config switcher end to end"
```

---

### Task 10: Final plan sanity check and handoff

**Files:**
- Review: `docs/superpowers/specs/2026-04-14-claude-config-switcher-design.md`
- Review: `docs/superpowers/plans/2026-04-14-claude-config-switcher.md`

- [ ] **Step 1: Compare the implementation plan against the spec**

Confirm every spec area has at least one implementation task:
- file layout
- registry precedence
- token resolution
- partial write-back
- `managedEnvOverrideKeys`
- `enabledPlugins` replacement
- current-state errors

- [ ] **Step 2: Review for task size and sequencing**

Confirm each task is independently understandable and each step is a single action.

- [ ] **Step 3: Run a document sanity read**

Read the whole plan and remove duplication, vague wording, or missing file paths.

- [ ] **Step 4: Save final edits and verify the plan file exists**

Run:

```bash
python - <<'PY'
from pathlib import Path
path = Path('docs/superpowers/plans/2026-04-14-claude-config-switcher.md')
assert path.exists(), path
print(path)
PY
```

Expected: prints the plan path.

- [ ] **Step 5: Commit**

```bash
git add docs/superpowers/plans/2026-04-14-claude-config-switcher.md
git commit -m "docs: add claude config switcher implementation plan"
```

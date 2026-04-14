# Ignore Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Apply the approved ignore strategy by updating `.gitignore` and creating `.claudeignore` without changing any other file.

**Architecture:** This change is intentionally narrow. The implementation rewrites `.gitignore` to the exact approved content, creates `.claudeignore` with the exact approved content, and verifies both file contents plus repository boundaries with `git status --short`. No cache cleanup, spec edits, or broader ignore-template work is part of this plan.

**Tech Stack:** git, plain text ignore files, Claude Code workflow

---

## Planned file structure

### Files to modify
- `.gitignore` — replace its current minimal content with the exact approved ignore rules.

### Files to create
- `.claudeignore` — add Claude context ignore rules that mirror the approved local-state boundaries.

### Files to verify but not modify
- `docs/superpowers/specs/2026-04-14-ignore-implementation-design.md` — reference only; use as the source of truth for exact file contents.

### Hard boundary
- Only `.gitignore` and `.claudeignore` may be changed.
- Do not edit, stage, delete, or create any other file.
- Do not remove `scripts/__pycache__/` or any other existing local cache directory in this plan.
- This plan covers implementation and verification only. Commit workflow is outside the scope of this plan.

---

### Task 1: Rewrite `.gitignore` to the exact approved content

**Files:**
- Modify: `.gitignore`
- Reference: `docs/superpowers/specs/2026-04-14-ignore-implementation-design.md:47-65`

- [ ] **Step 1: Read the current `.gitignore` and the approved target block**

Read:
- `.gitignore`
- `docs/superpowers/specs/2026-04-14-ignore-implementation-design.md`

Confirm that the current file contains only:

```gitignore
.worktrees/
```

And confirm that the spec requires this exact final content:

```gitignore
.worktrees/

# Local Claude runtime config
.claude/settings.local.json
.claude/provider-profiles.json
.claude/plugin-groups.json

# Python caches
__pycache__/
*.py[cod]

# Test caches
.pytest_cache/
```

- [ ] **Step 2: Record the pre-change repository boundary**

Run:

```bash
git status --short
```

Expected before the edit:
- `.gitignore` is not modified yet
- no staged changes were introduced by this plan yet

This establishes the pre-change boundary without assuming any specific local noise is present.

- [ ] **Step 3: Replace `.gitignore` with the approved content**

Write exactly:

```gitignore
.worktrees/

# Local Claude runtime config
.claude/settings.local.json
.claude/provider-profiles.json
.claude/plugin-groups.json

# Python caches
__pycache__/
*.py[cod]

# Test caches
.pytest_cache/
```

Do not add or preserve any other lines.

- [ ] **Step 4: Read `.gitignore` back and verify it matches exactly**

Read `.gitignore` and compare line-for-line with the approved block above.

---

### Task 2: Create `.claudeignore` with the exact approved content

**Files:**
- Create: `.claudeignore`
- Reference: `docs/superpowers/specs/2026-04-14-ignore-implementation-design.md:67-80`

- [ ] **Step 1: Confirm `.claudeignore` is not already present in the plan target state**

Run:

```bash
git status --short
```

Expected before creation:
- `.claudeignore` is not already staged or modified by this plan

- [ ] **Step 2: Create `.claudeignore` with the approved content**

Write exactly:

```gitignore
.worktrees/

# Local Claude runtime config
.claude/settings.local.json
.claude/provider-profiles.json
.claude/plugin-groups.json

# Python and test caches
__pycache__/
.pytest_cache/
```

- [ ] **Step 3: Read `.claudeignore` back and verify it matches exactly**

Read `.claudeignore` and compare line-for-line with the approved block above.

---

### Task 3: Verify repository boundaries after both changes

**Files:**
- Verify: `.gitignore`
- Verify: `.claudeignore`
- Verify only: repository status

- [ ] **Step 1: Read both target files and compare against the spec**

Read:
- `.gitignore`
- `.claudeignore`
- `docs/superpowers/specs/2026-04-14-ignore-implementation-design.md`

Confirm:
- `.gitignore` matches the exact approved block
- `.claudeignore` matches the exact approved block
- neither file contains a rule that ignores all of `.claude/`

- [ ] **Step 2: Run the repository boundary check**

Run:

```bash
git status --short
```

Expected:
- only `.gitignore` and `.claudeignore` may appear as new changes caused by this plan
- no other file may appear as created, modified, deleted, or staged because of this plan

- [ ] **Step 3: Verify the Git ignore behavior on the real target paths**

Run:

```bash
git check-ignore .claude/settings.local.json .claude/provider-profiles.json .claude/plugin-groups.json
```

Expected:
- each target path is reported as ignored by `.gitignore`
- there is no rule in either target file that ignores all of `.claude/`

- [ ] **Step 4: Verify `.claudeignore` by exact file-content comparison**

Read `.claudeignore` again and confirm it still matches the exact approved block from the spec.

- [ ] **Step 5: Summarize the exact evidence before claiming completion**

Record the verification evidence:
- `.gitignore` exact-match readback succeeded
- `.claudeignore` exact-match readback succeeded
- `git status --short` stayed within the allowed file boundary
- `git check-ignore` confirmed the intended local-state paths are ignored

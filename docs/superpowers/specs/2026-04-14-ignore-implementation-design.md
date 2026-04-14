# Ignore Implementation Design

**Date:** 2026-04-14  
**Topic:** Implement project `.gitignore` and `.claudeignore`

## Goal

Apply the approved ignore strategy by updating `.gitignore` and creating `.claudeignore`, without broadening scope beyond the reviewed design.

## Scope

This implementation changes exactly two files:
- modify `/E:/xen/code/claude/skills/all-skills/provider-change/.gitignore`
- create `/E:/xen/code/claude/skills/all-skills/provider-change/.claudeignore`

The blocks shown later in this document are the exact required final contents of those two files.

This implementation does not:
- delete generated cache directories
- commit the ignore strategy spec document
- ignore the entire `.claude/` directory
- add unrelated editor, OS, or tool ignore templates
- modify, create, delete, or stage any file other than `.gitignore` and `.claudeignore`

## File responsibilities

### `.gitignore`

Define what Git should not track.

For this implementation, it will ignore:
- `.worktrees/`
- local Claude runtime files in `.claude/`
- Python cache files
- pytest cache files

### `.claudeignore`

Define what Claude should not read by default.

For this implementation, it will ignore:
- `.worktrees/`
- local Claude runtime files in `.claude/`
- Python and pytest cache directories

It will not ignore the entire `.claude/` directory, because this project may later contain shared Claude configuration that should remain visible.

## Final file contents

### `.gitignore`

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

### `.claudeignore`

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

## Verification

After implementation:

1. Read `.gitignore` and confirm it matches the exact approved content in this document.
2. Read `.claudeignore` and confirm it exists and matches the exact approved content in this document.
3. Run `git status --short` and confirm no file other than `.gitignore` and `.claudeignore` was created, modified, deleted, or staged by this step.
4. Confirm the implementation did not add a rule that ignores all of `.claude/`.

## Completion criteria

This work is complete only if:
- `.gitignore` matches the approved design
- `.claudeignore` exists and matches the approved design
- no extra ignore rules were added
- `.claude/` remains partially visible except for the explicitly ignored local files

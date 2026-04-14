# Ignore Strategy Design

**Date:** 2026-04-14  
**Topic:** Project `.gitignore` and `.claudeignore` optimization

## Goal

Add and refine project-level `.gitignore` and `.claudeignore` rules so the repository avoids committing local runtime noise, and Claude avoids reading irrelevant local state and cache files.

## Problem

The project currently has a minimal `.gitignore` and no `.claudeignore`.

Current state:
- `.gitignore` contains only `.worktrees/`
- `.claudeignore` does not exist
- `.claude/settings.local.json` is local runtime state
- `.claude/provider-profiles.json` and `.claude/plugin-groups.json` are treated in this project as local testing or personal configuration
- Python cache and test cache files can be produced by the validation scripts in this repo

Without a clearer ignore strategy:
- local Claude configuration can be committed by mistake
- worktree and cache noise can pollute git status
- Claude can spend context on local-only files that should not shape project decisions

## Design Decision

Use a two-file strategy with overlapping but distinct responsibilities:

- `.gitignore` defines **version-control boundaries**
- `.claudeignore` defines **Claude context boundaries**

Do **not** ignore the entire `.claude/` directory. Ignore only the known local-state files inside it.

## Why not ignore all of `.claude/`

Ignoring the whole `.claude/` directory would be simple, but too broad.

It would hide two different categories under one rule:
- local runtime or personal state that should stay untracked
- future project-level Claude configuration that may be intentionally shared

This project already distinguishes those concerns. A narrow rule set preserves that distinction and avoids blocking future shared configuration.

## Managed ignore targets

### Files to ignore in both `.gitignore` and `.claudeignore`

```gitignore
.worktrees/
.claude/settings.local.json
.claude/provider-profiles.json
.claude/plugin-groups.json
__pycache__/
.pytest_cache/
```

### Extra Git-only pattern

Add this to `.gitignore` as well:

```gitignore
*.py[cod]
```

Reason:
- Git should ignore stray compiled Python files even if they appear outside `__pycache__/`
- `.claudeignore` can stay slightly narrower because directory-level cache exclusions already remove the main Claude context noise

## Final proposed file contents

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

## Expected outcomes

After applying this design:

### Git behavior
- local Claude runtime files are not committed accidentally
- Python and pytest cache files do not pollute version control
- worktree contents remain outside normal repository tracking

### Claude behavior
- Claude avoids reading local-only runtime state by default
- Claude avoids duplicate or irrelevant worktree content
- context stays focused on the real project files rather than local noise

## Trade-offs

### Advantages
- precise rules instead of an overbroad directory ignore
- preserves room for future shared `.claude/` files
- matches the project's current local-versus-shared distinction
- small enough to understand at a glance

### Costs
- requires maintaining a few explicit paths instead of one broad rule
- if new local-only `.claude/` files are added later, the ignore lists must be updated deliberately

## Non-goals

This design does not:
- add a large generic ignore template for unrelated tools
- ignore the whole `.claude/` directory
- redefine whether these local Claude files should become shared in the future

If the project later promotes `provider-profiles.json` or `plugin-groups.json` into shared configuration, this design should be revisited.

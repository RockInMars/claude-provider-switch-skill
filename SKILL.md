---
name: claude-config-switcher
description: Switch Claude project provider profiles and plugin groups. Use this whenever the user wants to switch provider URLs, API tokens, model versions, plugin groups, or inspect the current Claude project configuration.
---

Use this skill when the user wants to inspect or switch a project's Claude provider configuration.

This skill manages two independent selections:
- **profile**: provider URL, token source, model defaults, and provider-specific env overrides
- **plugin group**: the set of project plugins to enable

The skill reads registries from both scopes and resolves them with **project over global precedence**:
- project profile registry: `.claude/provider-profiles.json`
- global profile registry: `~/.claude/provider-profiles.json`
- project plugin registry: `.claude/plugin-groups.json`
- global plugin registry: `~/.claude/plugin-groups.json`

When the same name exists in both scopes, the project entry replaces the global entry entirely.

## What this skill updates

This skill writes only the fields it owns in `.claude/settings.local.json` and preserves unrelated settings.

Owned top-level fields:
- `model`
- `enabledPlugins`
- `managedEnvOverrideKeys`
- `activeProfile`
- `activePluginGroup`
- `providerSource`
- `pluginGroupSource`
- `generatedBySkill`
- `generatedAt`

Owned env keys:
- `ANTHROPIC_BASE_URL`
- `ANTHROPIC_AUTH_TOKEN`
- `ANTHROPIC_DEFAULT_MODEL`
- `ANTHROPIC_DEFAULT_HAIKU_MODEL`
- `ANTHROPIC_DEFAULT_SONNET_MODEL`
- `ANTHROPIC_DEFAULT_OPUS_MODEL`
- any dynamic keys listed in the selected profile's `envOverrides`

## Workflow

### 1. Inspect current state first when the user is unsure
If the user asks what is active now, or asks a vague switching question, run:

```bash
python scripts/show_current.py --project-dir .
```

Use the result to explain:
- active profile
- active plugin group
- provider source
- plugin group source
- current model
- enabled plugins
- managed env override keys

### 2. List available choices when needed
If the user wants to browse or confirm available profiles, run:

```bash
python scripts/list_profiles.py --project-dir .
```

If the user wants to browse or confirm available plugin groups, run:

```bash
python scripts/list_plugin_groups.py --project-dir .
```

Summarize the relevant names, labels, source, and key details. Do not dump raw JSON unless the user asks.

### 3. Apply a selection
Use `scripts/apply_config.py` to perform the change.

Switch both dimensions:

```bash
python scripts/apply_config.py --project-dir . --profile <profile-name> --plugin-group <group-name>
```

Switch only profile:

```bash
python scripts/apply_config.py --project-dir . --profile <profile-name>
```

Switch only plugin group:

```bash
python scripts/apply_config.py --project-dir . --plugin-group <group-name>
```

## Selection rules

- If the user specifies both `profile` and `plugin group`, apply both.
- If the user specifies only one dimension, preserve the currently active value of the other dimension.
- If the user specifies only one dimension but the other active value is not recorded in `settings.local.json`, stop and ask for both explicitly.
- For token resolution, use `tokenEnv` first. If that env var is missing, fall back to `token` when present. If neither is available, fail with a clear error.
- Normalize plugin lists by removing duplicates while preserving order.
- For model defaults, `models.default` is required. Missing `haiku`, `sonnet`, or `opus` inherit from `default`.
- Before writing new provider env overrides, remove the previous managed override keys recorded in `managedEnvOverrideKeys`.

## Response style

After a successful switch, report:
- selected profile
- selected plugin group
- provider source
- plugin group source
- effective default model
- enabled plugin list
- whether the token came from `env` or `fallback-token`

If the user asks for registry authoring help, consult `references/schema.md`.
If the user asks for example requests or usage patterns, consult `references/examples.md`.

## Guardrails

- Do not modify unrelated keys in `.claude/settings.local.json`.
- Do not invent profile or plugin group names.
- Do not guess missing selections when only one dimension is provided and the other is unknown.
- Treat registry files as declarative data; do not deep merge same-name entries across scopes.

# Usage examples

## Inspect what is active now

User request:

> Show me the current Claude provider setup for this project.

Typical flow:

```bash
python scripts/show_current.py --project-dir .
```

Expected summary shape:
- active profile
- active plugin group
- provider source
- plugin group source
- model
- enabled plugins
- managed env override keys

## List available profiles

User request:

> What provider profiles can I switch to?

Typical flow:

```bash
python scripts/list_profiles.py --project-dir .
```

Example response summary:
- `proxy-work` — project — `https://provider.example` — default model `claude-sonnet-4-6`
- `backup` — global — `https://backup.example` — default model `claude-opus-4-6`

## List available plugin groups

User request:

> What plugin groups are defined here?

Typical flow:

```bash
python scripts/list_plugin_groups.py --project-dir .
```

Example response summary:
- `coding` — project — 4 plugins
- `review` — global — 2 plugins

## Switch both profile and plugin group

User request:

> Switch this project to profile `proxy-work` and plugin group `coding`.

Command:

```bash
python scripts/apply_config.py --project-dir . --profile proxy-work --plugin-group coding
```

Expected response summary:
- active profile: `proxy-work`
- active plugin group: `coding`
- provider source: `project` or `global`
- plugin group source: `project` or `global`
- model: effective default model
- enabled plugins: normalized plugin list
- token source: `env` or `fallback-token`

## Switch only the profile

User request:

> Keep the current plugins, but switch provider to `proxy-work`.

Command:

```bash
python scripts/apply_config.py --project-dir . --profile proxy-work
```

Behavior:
- updates provider URL, token, model env keys, and profile-owned env overrides
- preserves the current active plugin group
- fails if `activePluginGroup` is missing from `settings.local.json`

## Switch only the plugin group

User request:

> Keep the current provider, but switch plugins to `coding`.

Command:

```bash
python scripts/apply_config.py --project-dir . --plugin-group coding
```

Behavior:
- updates `enabledPlugins`, `activePluginGroup`, and `pluginGroupSource`
- preserves the current active profile and provider env settings
- fails if `activeProfile` is missing from `settings.local.json`

## Error example: unknown selection

User request:

> Switch to profile `does-not-exist`.

Expected behavior:
- command exits non-zero
- stderr explains that the profile is unknown
- error includes the list of available profile names

## Error example: token cannot be resolved

Bad profile shape:

```json
{
  "profiles": {
    "broken": {
      "baseUrl": "https://provider.example",
      "tokenEnv": "MISSING_TOKEN",
      "models": {
        "default": "claude-sonnet-4-6"
      }
    }
  }
}
```

Expected behavior:
- if `MISSING_TOKEN` is unset and there is no `token`, the switch fails with a clear token resolution error

## Manual verification checklist

Use this checklist during end-to-end validation against a real project configuration.

### Setup
- ensure `.claude/provider-profiles.json` exists if profile switching is being tested
- ensure `.claude/plugin-groups.json` exists if plugin switching is being tested
- inspect `.claude/settings.local.json` before changes
- note any unrelated keys that must survive the write, such as `permissions` or custom `env` entries

### Verification pass 1: inspection commands
- run `python scripts/show_current.py --project-dir .`
- run `python scripts/list_profiles.py --project-dir .`
- run `python scripts/list_plugin_groups.py --project-dir .`
- confirm the reported names and source fields match the registry contents

### Verification pass 2: apply commands
- run a combined switch with `--profile` and `--plugin-group`
- run a profile-only switch
- run a plugin-group-only switch
- after each run, inspect `.claude/settings.local.json`

### What to confirm after each apply
- `model` equals the selected profile's `models.default`
- `enabledPlugins` matches the selected plugin group after dedupe
- `activeProfile` and `activePluginGroup` are updated correctly
- `providerSource` and `pluginGroupSource` are correct
- provider env keys are rewritten correctly
- stale keys from the previous `managedEnvOverrideKeys` list are removed
- new `managedEnvOverrideKeys` matches the active profile's dynamic overrides
- unrelated top-level keys remain unchanged
- unrelated `env` keys remain unchanged

### Error-path checks
- unknown profile returns a clear error
- unknown plugin group returns a clear error
- missing token source returns a clear error
- profile-only switch fails if `activePluginGroup` is absent
- plugin-only switch fails if `activeProfile` is absent

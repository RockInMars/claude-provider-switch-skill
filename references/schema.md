# Schema reference

This skill reads two registry files, each with a project-local and global variant:

- Profiles:
  - project: `.claude/provider-profiles.json`
  - global: `~/.claude/provider-profiles.json`
- Plugin groups:
  - project: `.claude/plugin-groups.json`
  - global: `~/.claude/plugin-groups.json`

Resolution rule: project entries override global entries by name. Same-name entries are replaced as whole objects, not deep merged.

## Profile registry schema

```json
{
  "profiles": {
    "proxy-work": {
      "label": "Proxy Work",
      "baseUrl": "https://provider.example",
      "tokenEnv": "WORK_TOKEN",
      "token": "optional-fallback-token",
      "models": {
        "default": "claude-sonnet-4-6",
        "haiku": "claude-haiku-4-5-20251001",
        "sonnet": "claude-sonnet-4-6",
        "opus": "claude-opus-4-6"
      },
      "envOverrides": {
        "API_TIMEOUT_MS": "3000000"
      }
    }
  }
}
```

### Profile fields

- `label` *(optional string)*: human-friendly display name
- `baseUrl` *(string)*: provider base URL written to `env.ANTHROPIC_BASE_URL`
- `tokenEnv` *(optional string)*: env var name to read first for the auth token
- `token` *(optional string)*: fallback token if `tokenEnv` is missing or empty
- `models` *(object, required)*:
  - `default` *(required string)*
  - `haiku` *(optional string, defaults to `default`)*
  - `sonnet` *(optional string, defaults to `default`)*
  - `opus` *(optional string, defaults to `default`)*
- `envOverrides` *(optional object<string, string>)*: extra env keys this skill owns while the profile is active

### Token resolution

The skill resolves tokens in this order:
1. If `tokenEnv` is set and the environment variable has a value, use it.
2. Otherwise, if `token` is set, use `token`.
3. Otherwise, fail.

## Plugin group registry schema

```json
{
  "groups": {
    "coding": {
      "label": "Coding",
      "plugins": [
        "git",
        "github",
        "memory"
      ]
    }
  }
}
```

### Plugin group fields

- `label` *(optional string)*: human-friendly display name
- `plugins` *(optional array<string>)*: plugin identifiers to enable

The skill normalizes `plugins` by removing duplicates while preserving order.

## settings.local.json fields managed by this skill

Top-level fields:

```json
{
  "model": "claude-sonnet-4-6",
  "enabledPlugins": ["git", "github"],
  "managedEnvOverrideKeys": ["API_TIMEOUT_MS"],
  "activeProfile": "proxy-work",
  "activePluginGroup": "coding",
  "providerSource": "project",
  "pluginGroupSource": "global",
  "generatedBySkill": "claude-config-switcher",
  "generatedAt": "2026-04-14T00:00:00Z"
}
```

Env fields owned by this skill:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://provider.example",
    "ANTHROPIC_AUTH_TOKEN": "...",
    "ANTHROPIC_DEFAULT_MODEL": "claude-sonnet-4-6",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "claude-haiku-4-5-20251001",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "claude-sonnet-4-6",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "claude-opus-4-6",
    "API_TIMEOUT_MS": "3000000"
  }
}
```

Unrelated top-level settings and unrelated env keys are preserved.

## Partial switching behavior

- If both `profile` and `plugin group` are provided, switch both.
- If only one is provided, reuse the currently active value of the other dimension.
- If only one is provided and the other active value is not recorded, the skill must fail instead of guessing.

## Managed env cleanup behavior

Before applying a new profile, the skill removes:
- fixed provider env keys it owns
- previous dynamic override keys listed in `managedEnvOverrideKeys`

Then it writes the new provider env values and new dynamic overrides.

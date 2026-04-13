# 2026-04-14 claude-config-switcher design

## Summary

为当前项目创建一个 Claude Code skill：`claude-config-switcher`。这个 skill 用于切换项目级 Claude 配置中的两类独立维度：

1. provider/profile：包含 `baseUrl`、token 来源、默认模型版本、可选 provider 相关环境变量。
2. plugin group：包含按用途分组的插件列表，最终写入自定义字段 `enabledPlugins`。

设计目标是让用户能够在项目内安全、可重复地切换 provider 和插件组，同时保留项目中其他 Claude 配置不被覆盖。

## Goals

- 支持切换 provider/profile。
- 支持切换 plugin group。
- 支持只切其中一个维度，保留另一个维度。
- 支持项目级配置覆盖全局级配置。
- 支持 token 的环境变量优先、明文 fallback。
- 将最终结果写入项目的 `.claude/settings.local.json`。
- 仅接管与本 skill 相关的字段，不破坏无关配置。

## Non-goals

第一版不包含以下能力：

- token 加密存储
- 远程拉取 profile 或插件组
- profile 继承
- plugin group 继承
- 模糊匹配 profile 名称或 group 名称
- 批量切换多个项目
- 编辑器式的 profile 管理 UI

## File layout

### Project-level files

```text
.claude/
  settings.local.json
  provider-profiles.json
  plugin-groups.json
```

### Global fallback files

```text
<user-home>/.claude/
  provider-profiles.json
  plugin-groups.json
```

Global registry files are resolved from the current user's home directory at runtime. Implementations must not hardcode OS-specific absolute paths or treat `~` as a plain literal string.

### Responsibilities

- `.claude/settings.local.json`
  - 项目运行态配置。
  - 由 skill 在切换时更新。
- `provider-profiles.json`
  - provider/profile registry。
- `plugin-groups.json`
  - plugin group registry。

## Data model

### provider-profiles.json

```json
{
  "version": 1,
  "profiles": {
    "proxy-work": {
      "label": "Work proxy",
      "baseUrl": "https://codex.jc-space.cloud/",
      "tokenEnv": "ANTHROPIC_AUTH_TOKEN",
      "token": "optional-fallback-token",
      "models": {
        "default": "gpt-5.4",
        "haiku": "gpt-5.2",
        "sonnet": "gpt-5.4",
        "opus": "gpt-5.4"
      },
      "envOverrides": {
        "API_TIMEOUT_MS": "3000000"
      }
    }
  }
}
```

#### Field rules

- `version`: schema version. First version is `1`.
- `profiles.<name>`: profile key.
- `label`: optional display label.
- `baseUrl`: required.
- `tokenEnv`: optional. If present, resolve this env var first.
- `token`: optional fallback token.
- `models`: expected keys are `default`, `haiku`, `sonnet`, `opus`.
- `envOverrides`: optional string map for provider-specific env values.

### plugin-groups.json

```json
{
  "version": 1,
  "groups": {
    "coding": {
      "label": "Coding workflow",
      "plugins": [
        "feature-dev:feature-dev",
        "superpowers:verification-before-completion",
        "superpowers:requesting-code-review"
      ]
    }
  }
}
```

#### Field rules

- `version`: schema version. First version is `1`.
- `groups.<name>.label`: optional display label.
- `groups.<name>.plugins`: ordered plugin name list.
- 插件列表需要去重，但保持用户定义顺序。
- `enabledPlugins` is fully owned by the skill and is derived entirely from the active plugin group.
- When the active plugin group changes, `enabledPlugins` is replaced as a whole.
- Empty plugin groups must be written as `[]`, not omitted.
- 第一版不支持 group inheritance。

### Target settings.local.json shape

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://codex.jc-space.cloud/",
    "ANTHROPIC_AUTH_TOKEN": "resolved-token-value",
    "ANTHROPIC_DEFAULT_MODEL": "gpt-5.4",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "gpt-5.2",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "gpt-5.4",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "gpt-5.4",
    "API_TIMEOUT_MS": "3000000"
  },
  "model": "gpt-5.4",
  "enabledPlugins": [
    "feature-dev:feature-dev",
    "superpowers:verification-before-completion",
    "superpowers:requesting-code-review"
  ],
  "managedEnvOverrideKeys": [
    "API_TIMEOUT_MS"
  ],
  "activeProfile": "proxy-work",
  "activePluginGroup": "coding",
  "providerSource": "project",
  "pluginGroupSource": "global",
  "generatedBySkill": "claude-config-switcher",
  "generatedAt": "2026-04-14T12:34:56Z",
  "permissions": {
    "allow": [
      "Bash(node:*)"
    ]
  }
}
```

## Source precedence

### Registry resolution

For both profiles and plugin groups:

1. Read project-level registry first.
2. Read global registry second.
3. If the same name exists in both places, project-level definition wins.
4. Same-name project-level profiles or plugin groups replace the global definition entirely.
5. Version 1 does not support deep merge between project-level and global-level entries.

### Token resolution

For one profile:

1. If `tokenEnv` exists, resolve the named environment variable first.
2. If the env var is missing, use `token` as fallback.
3. If neither is available, fail the operation and do not write config.

### Current state resolution

When the user switches only one dimension:

1. Read `activeProfile` and `activePluginGroup` from `.claude/settings.local.json`.
2. If the other dimension is missing, do not infer it from existing env or plugin fields.
3. Return an actionable error asking the user to set both or initialize the missing dimension first.

## Write-back strategy

The skill must use partial ownership, not full-file overwrite.

### Owned top-level fields

- `model`
- `enabledPlugins`
- `managedEnvOverrideKeys`
- `activeProfile`
- `activePluginGroup`
- `providerSource`
- `pluginGroupSource`
- `generatedBySkill`
- `generatedAt`

### Owned env keys

- `ANTHROPIC_BASE_URL`
- `ANTHROPIC_AUTH_TOKEN`
- `ANTHROPIC_DEFAULT_MODEL`
- `ANTHROPIC_DEFAULT_HAIKU_MODEL`
- `ANTHROPIC_DEFAULT_SONNET_MODEL`
- `ANTHROPIC_DEFAULT_OPUS_MODEL`
- any keys from `envOverrides`

### Dynamic env ownership

- `managedEnvOverrideKeys` records which dynamic `envOverrides` keys were written by the skill in the last successful apply.
- On later switches, keys still required by the next profile must be updated.
- Keys listed in `managedEnvOverrideKeys` but not required by the next profile must be removed.
- This cleanup rule applies only to previously managed override keys and must not remove unrelated user env values.

### Model consistency

- Top-level `model` must always equal `models.default`.
- `env.ANTHROPIC_DEFAULT_MODEL` must always equal `models.default`.
- Version 1 does not allow these two values to diverge.

### Fields the skill must preserve

- `permissions`
- unknown top-level fields
- unknown `env` keys outside the owned set

This is necessary so the skill acts as a focused config switcher instead of rebuilding unrelated user settings.

## Runtime behaviors

### Show current state

Supported requests include:

- “当前项目正在用哪个 provider？”
- “当前启用了哪个 plugin group？”
- “show current claude profile”

Expected output:

- active profile name
- profile source: `project` or `global`
- active plugin group name
- plugin group source: `project` or `global`
- current model mapping summary
- current enabled plugin list summary

### List provider profiles

Supported requests include:

- “列出可用 provider”
- “show profiles”

Expected output:

- profile name
- label
- source
- baseUrl
- model summary

### List plugin groups

Supported requests include:

- “列出可用插件组”
- “show plugin groups”

Expected output:

- group name
- label
- source
- plugin count
- plugin list

### Switch only the profile

Supported requests include:

- “切到 proxy-work provider”
- “把当前项目 profile 改成 openai-default”

Expected output:

- previous profile -> next profile
- preserved plugin group
- updated env keys
- token source: env or fallback token

### Switch only the plugin group

Supported requests include:

- “启用 coding 插件组”
- “切到 review group”

Expected output:

- previous plugin group -> next plugin group
- preserved profile
- updated plugin list
- `enabledPlugins` replaced as a whole

### Switch both dimensions

Supported requests include:

- “切到 proxy-work + coding”
- “用 openai-default，并启用 lean 插件组”

Expected output:

- final active profile
- final active plugin group
- change summary

## Error handling

### Unknown profile or plugin group

The skill should:

- state which name was not found
- show the available candidates
- identify where candidates came from when useful

### Invalid registry file

The skill should:

- show the file path
- describe the parse or schema failure
- give a minimal correction hint

### Incomplete current state

If the user switches only one dimension but the other dimension is not recorded:

- do not guess
- ask the user to initialize both dimensions or specify both in the current switch

### Token resolution failure

The skill should:

- identify the missing env var name
- identify the profile name
- say whether fallback token exists
- stop before writing bad config

## Implementation shape

The skill should combine prompt instructions with helper scripts.

### Skill responsibilities

`SKILL.md` should define:

- when the skill triggers
- how to map user intent to operations
- when to call helper scripts
- how to summarize results back to the user

### Script responsibilities

Suggested scripts:

```text
scripts/
  show_current.py
  list_profiles.py
  list_plugin_groups.py
  apply_config.py
```

#### show_current.py

- Read current `.claude/settings.local.json`
- Summarize active profile, plugin group, and owned fields

#### list_profiles.py

- Read project/global profile registries
- Merge by precedence
- Show source information

#### list_plugin_groups.py

- Read project/global plugin registries
- Merge by precedence
- Show source information

#### apply_config.py

- Resolve requested profile and/or plugin group
- Read current state if one dimension must be preserved
- Resolve token source
- Merge owned fields into `.claude/settings.local.json`
- Preserve unrelated fields

## Testing strategy

### Schema and parsing tests

- valid provider registry parses correctly
- valid plugin registry parses correctly
- malformed JSON produces actionable errors
- missing required fields produce actionable errors

### Behavior tests

- project-level profile overrides global-level profile
- project-level plugin group overrides global-level plugin group
- `tokenEnv` wins over `token`
- fallback `token` works if env var is missing
- switching only one dimension preserves the other
- missing current state blocks one-dimensional switching

### Write-back tests

- owned top-level fields are updated correctly
- owned env keys are updated correctly
- `permissions` are preserved
- unrelated top-level fields are preserved
- unrelated env keys are preserved
- `enabledPlugins` is written from the selected plugin group

## Success criteria

Version 1 is successful if it can:

1. list available profiles
2. list available plugin groups
3. switch only the profile
4. switch only the plugin group
5. switch both dimensions
6. preserve unrelated project Claude settings
7. fail clearly when token resolution or registry lookup fails

## Recommended skill name

Preferred name: `claude-config-switcher`

Reason:

- it describes both provider switching and plugin group switching
- it is more accurate than `provider-change`, which sounds too narrow

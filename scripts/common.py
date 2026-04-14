from __future__ import annotations

import copy
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_CLAUDE_DIR = Path('.claude')
PROFILE_FILE_NAME = 'provider-profiles.json'
PLUGIN_FILE_NAME = 'plugin-groups.json'
SETTINGS_FILE_NAME = 'settings.local.json'
SKILL_NAME = 'claude-config-switcher'
PROFILE_REGISTRY_KEY = 'profiles'
PLUGIN_REGISTRY_KEY = 'groups'
SOURCE_PROJECT = 'project'
SOURCE_GLOBAL = 'global'
CURRENT_STATE_KEYS = (
    'activeProfile',
    'activePluginGroup',
    'providerSource',
    'pluginGroupSource',
    'model',
    'enabledPlugins',
    'managedEnvOverrideKeys',
)
OWNED_TOP_LEVEL_KEYS = (
    'model',
    'enabledPlugins',
    'managedEnvOverrideKeys',
    'activeProfile',
    'activePluginGroup',
    'providerSource',
    'pluginGroupSource',
    'generatedBySkill',
    'generatedAt',
)
OWNED_MODEL_ENV_KEYS = {
    'ANTHROPIC_BASE_URL',
    'ANTHROPIC_AUTH_TOKEN',
    'ANTHROPIC_DEFAULT_MODEL',
    'ANTHROPIC_DEFAULT_HAIKU_MODEL',
    'ANTHROPIC_DEFAULT_SONNET_MODEL',
    'ANTHROPIC_DEFAULT_OPUS_MODEL',
}


JsonMap = dict[str, Any]
ResolvedEntry = dict[str, Any]
ResolvedRegistry = dict[str, ResolvedEntry]


class ConfigSwitchError(ValueError):
    pass


def project_claude_dir(project_dir: Path) -> Path:
    return project_dir / PROJECT_CLAUDE_DIR


def user_claude_dir() -> Path:
    return Path.home() / '.claude'


def settings_path(project_dir: Path) -> Path:
    return project_claude_dir(project_dir) / SETTINGS_FILE_NAME


def project_profile_registry_path(project_dir: Path) -> Path:
    return project_claude_dir(project_dir) / PROFILE_FILE_NAME


def global_profile_registry_path() -> Path:
    return user_claude_dir() / PROFILE_FILE_NAME


def project_plugin_registry_path(project_dir: Path) -> Path:
    return project_claude_dir(project_dir) / PLUGIN_FILE_NAME


def global_plugin_registry_path() -> Path:
    return user_claude_dir() / PLUGIN_FILE_NAME


def load_json_if_exists(path: Path) -> JsonMap:
    if not path.exists():
        return {}
    with path.open('r', encoding='utf-8') as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f'Expected JSON object in {path}')
    return data


def write_json(path: Path, data: JsonMap) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_json(data), encoding='utf-8')


def dump_json(data: JsonMap | list[JsonMap]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def registry_entries(registry: JsonMap, entry_key: str) -> JsonMap:
    entries = registry.get(entry_key, {})
    if entries is None:
        return {}
    if not isinstance(entries, dict):
        raise ValueError(f'Expected "{entry_key}" to be an object')
    return entries


def load_profile_registries(project_dir: Path) -> tuple[JsonMap, JsonMap]:
    project_registry = load_json_if_exists(project_profile_registry_path(project_dir))
    global_registry = load_json_if_exists(global_profile_registry_path())
    return project_registry, global_registry


def load_plugin_registries(project_dir: Path) -> tuple[JsonMap, JsonMap]:
    project_registry = load_json_if_exists(project_plugin_registry_path(project_dir))
    global_registry = load_json_if_exists(global_plugin_registry_path())
    return project_registry, global_registry


def load_settings(project_dir: Path) -> JsonMap:
    return load_json_if_exists(settings_path(project_dir))


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return ordered


def merge_named_entries(global_entries: JsonMap, project_entries: JsonMap) -> JsonMap:
    merged = dict(global_entries)
    merged.update(project_entries)
    return merged


def entry_sources(global_entries: JsonMap, project_entries: JsonMap) -> dict[str, str]:
    sources = {name: SOURCE_GLOBAL for name in global_entries}
    for name in project_entries:
        sources[name] = SOURCE_PROJECT
    return sources


def resolve_named_entries(global_entries: JsonMap, project_entries: JsonMap) -> ResolvedRegistry:
    merged = merge_named_entries(global_entries, project_entries)
    sources = entry_sources(global_entries, project_entries)
    return {
        name: {
            'value': copy.deepcopy(value),
            'source': sources[name],
        }
        for name, value in merged.items()
    }


def resolve_profiles(project_dir: Path) -> ResolvedRegistry:
    project_registry, global_registry = load_profile_registries(project_dir)
    return resolve_named_entries(
        registry_entries(global_registry, PROFILE_REGISTRY_KEY),
        registry_entries(project_registry, PROFILE_REGISTRY_KEY),
    )


def resolve_plugin_groups(project_dir: Path) -> ResolvedRegistry:
    project_registry, global_registry = load_plugin_registries(project_dir)
    resolved = resolve_named_entries(
        registry_entries(global_registry, PLUGIN_REGISTRY_KEY),
        registry_entries(project_registry, PLUGIN_REGISTRY_KEY),
    )
    for entry in resolved.values():
        value = entry.get('value', {})
        plugins = value.get('plugins')
        if isinstance(plugins, list):
            value['plugins'] = dedupe_keep_order([str(plugin) for plugin in plugins])
    return resolved


def load_current_settings_summary(project_dir: Path) -> JsonMap:
    settings = load_settings(project_dir)
    summary: JsonMap = {}
    for key in CURRENT_STATE_KEYS:
        if key == 'enabledPlugins':
            plugins = settings.get(key, [])
            summary[key] = [str(plugin) for plugin in plugins] if isinstance(plugins, list) else []
            continue
        if key == 'managedEnvOverrideKeys':
            override_keys = settings.get(key, [])
            summary[key] = [str(item) for item in override_keys] if isinstance(override_keys, list) else []
            continue
        summary[key] = settings.get(key)
    return summary


def list_resolved_profiles(project_dir: Path) -> list[JsonMap]:
    resolved = resolve_profiles(project_dir)
    items: list[JsonMap] = []
    for name in sorted(resolved):
        value = resolved[name].get('value', {})
        models = value.get('models')
        items.append(
            {
                'name': name,
                'label': value.get('label'),
                'source': resolved[name].get('source'),
                'baseUrl': value.get('baseUrl'),
                'models': copy.deepcopy(models) if isinstance(models, dict) else {},
            }
        )
    return items


def list_resolved_plugin_groups(project_dir: Path) -> list[JsonMap]:
    resolved = resolve_plugin_groups(project_dir)
    items: list[JsonMap] = []
    for name in sorted(resolved):
        value = resolved[name].get('value', {})
        plugins = value.get('plugins', [])
        plugin_list = [str(plugin) for plugin in plugins] if isinstance(plugins, list) else []
        items.append(
            {
                'name': name,
                'label': value.get('label'),
                'source': resolved[name].get('source'),
                'plugins': plugin_list,
                'pluginCount': len(plugin_list),
            }
        )
    return items


def get_resolved_profile(project_dir: Path, name: str) -> ResolvedEntry:
    resolved = resolve_profiles(project_dir)
    if name not in resolved:
        available = ', '.join(sorted(resolved)) or '(none)'
        raise ConfigSwitchError(f'Unknown profile: {name}. Available profiles: {available}')
    return copy.deepcopy(resolved[name])


def get_resolved_plugin_group(project_dir: Path, name: str) -> ResolvedEntry:
    resolved = resolve_plugin_groups(project_dir)
    if name not in resolved:
        available = ', '.join(sorted(resolved)) or '(none)'
        raise ConfigSwitchError(f'Unknown plugin group: {name}. Available groups: {available}')
    return copy.deepcopy(resolved[name])


def read_env_var(name: str) -> str | None:
    return os.environ.get(name)


def select_profile_token(profile_name: str, profile: JsonMap) -> tuple[str, str]:
    token_env = profile.get('tokenEnv')
    if isinstance(token_env, str) and token_env:
        token_value = read_env_var(token_env)
        if token_value:
            return token_value, 'env'
        fallback_token = profile.get('token')
        if isinstance(fallback_token, str) and fallback_token:
            return fallback_token, 'fallback-token'
        raise ConfigSwitchError(
            f'Token resolution failed for profile {profile_name}: env var {token_env} is missing and no fallback token is configured.'
        )
    fallback_token = profile.get('token')
    if isinstance(fallback_token, str) and fallback_token:
        return fallback_token, 'fallback-token'
    raise ConfigSwitchError(f'Token resolution failed for profile {profile_name}: neither tokenEnv nor token is available.')


def required_selection_name(requested_name: str | None, current_name: Any, kind: str) -> str:
    if requested_name:
        return requested_name
    if isinstance(current_name, str) and current_name:
        return current_name
    raise ConfigSwitchError(
        f'Cannot switch only one dimension because active{kind} is not recorded. Specify both --profile and --plugin-group, or initialize both first.'
    )


def owned_env_keys(dynamic_override_keys: list[str]) -> set[str]:
    return set(OWNED_MODEL_ENV_KEYS) | set(dynamic_override_keys)


def normalized_models(profile: JsonMap) -> JsonMap:
    models = profile.get('models')
    if not isinstance(models, dict):
        raise ConfigSwitchError('Selected profile is missing a valid models object.')
    default_model = models.get('default')
    if not isinstance(default_model, str) or not default_model:
        raise ConfigSwitchError('Selected profile is missing models.default.')
    result = {
        'default': default_model,
        'haiku': models.get('haiku', default_model),
        'sonnet': models.get('sonnet', default_model),
        'opus': models.get('opus', default_model),
    }
    for key, value in result.items():
        if not isinstance(value, str) or not value:
            raise ConfigSwitchError(f'Selected profile has invalid models.{key}.')
    return result


def normalized_env_overrides(profile: JsonMap) -> dict[str, str]:
    env_overrides = profile.get('envOverrides', {})
    if env_overrides is None:
        return {}
    if not isinstance(env_overrides, dict):
        raise ConfigSwitchError('Selected profile has invalid envOverrides.')
    normalized: dict[str, str] = {}
    for key, value in env_overrides.items():
        normalized[str(key)] = str(value)
    return normalized


def normalized_plugins(plugin_group: JsonMap) -> list[str]:
    plugins = plugin_group.get('plugins', [])
    if plugins is None:
        return []
    if not isinstance(plugins, list):
        raise ConfigSwitchError('Selected plugin group has invalid plugins list.')
    return dedupe_keep_order([str(plugin) for plugin in plugins])


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def apply_selection(project_dir: Path, requested_profile: str | None, requested_plugin_group: str | None) -> JsonMap:
    if not requested_profile and not requested_plugin_group:
        raise ConfigSwitchError('Nothing to apply. Specify --profile, --plugin-group, or both.')

    settings = load_settings(project_dir)
    current_summary = load_current_settings_summary(project_dir)

    profile_name = required_selection_name(requested_profile, current_summary.get('activeProfile'), 'Profile')
    plugin_group_name = required_selection_name(requested_plugin_group, current_summary.get('activePluginGroup'), 'PluginGroup')

    resolved_profile = get_resolved_profile(project_dir, profile_name)
    resolved_plugin_group = get_resolved_plugin_group(project_dir, plugin_group_name)
    profile_value = resolved_profile.get('value', {})
    plugin_group_value = resolved_plugin_group.get('value', {})

    token_value, token_source = select_profile_token(profile_name, profile_value)
    models = normalized_models(profile_value)
    env_overrides = normalized_env_overrides(profile_value)
    plugins = normalized_plugins(plugin_group_value)

    next_settings = copy.deepcopy(settings)
    env = next_settings.get('env', {})
    if not isinstance(env, dict):
        env = {}
        next_settings['env'] = env

    previous_override_keys = current_summary.get('managedEnvOverrideKeys', [])
    if not isinstance(previous_override_keys, list):
        previous_override_keys = []
    previous_override_keys = [str(item) for item in previous_override_keys]

    for key in owned_env_keys(previous_override_keys):
        env.pop(key, None)

    env['ANTHROPIC_BASE_URL'] = str(profile_value.get('baseUrl', ''))
    env['ANTHROPIC_AUTH_TOKEN'] = token_value
    env['ANTHROPIC_DEFAULT_MODEL'] = models['default']
    env['ANTHROPIC_DEFAULT_HAIKU_MODEL'] = models['haiku']
    env['ANTHROPIC_DEFAULT_SONNET_MODEL'] = models['sonnet']
    env['ANTHROPIC_DEFAULT_OPUS_MODEL'] = models['opus']
    env.update(env_overrides)
    next_settings['env'] = env

    next_settings['model'] = models['default']
    next_settings['enabledPlugins'] = plugins
    next_settings['managedEnvOverrideKeys'] = sorted(env_overrides)
    next_settings['activeProfile'] = profile_name
    next_settings['activePluginGroup'] = plugin_group_name
    next_settings['providerSource'] = resolved_profile.get('source')
    next_settings['pluginGroupSource'] = resolved_plugin_group.get('source')
    next_settings['generatedBySkill'] = SKILL_NAME
    next_settings['generatedAt'] = iso_timestamp()

    write_json(settings_path(project_dir), next_settings)

    return {
        'activeProfile': profile_name,
        'activePluginGroup': plugin_group_name,
        'providerSource': resolved_profile.get('source'),
        'pluginGroupSource': resolved_plugin_group.get('source'),
        'model': models['default'],
        'enabledPlugins': plugins,
        'managedEnvOverrideKeys': sorted(env_overrides),
        'tokenSource': token_source,
        'updatedEnvKeys': sorted(owned_env_keys(sorted(env_overrides))),
    }

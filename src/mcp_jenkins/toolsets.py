TOOL_GROUPS = {
    'get_all_items': 'jobs',
    'get_item': 'jobs',
    'query_items': 'jobs',
    'get_item_parameters': 'jobs',
    'build_item': 'builds',
    'get_running_builds': 'builds',
    'get_build': 'builds',
    'get_build_scripts': 'builds',
    'get_build_console_output': 'builds',
    'get_build_parameters': 'builds',
    'get_build_test_report': 'builds',
    'get_build_test_failures': 'builds',
    'stop_build': 'builds',
    'get_all_queue_items': 'queue',
    'get_queue_item': 'queue',
    'cancel_queue_item': 'queue',
    'get_all_build_artifacts': 'artifacts',
    'get_build_artifact': 'artifacts',
    'get_build_artifact_url': 'artifacts',
    'get_pending_inputs': 'pipeline_inputs',
    'submit_input': 'pipeline_inputs',
    'get_item_config': 'job_config',
    'set_item_config': 'job_config',
    'get_all_nodes': 'nodes',
    'get_node': 'nodes',
    'get_node_config': 'nodes',
    'set_node_config': 'nodes',
    'get_all_views': 'views',
    'get_view': 'views',
    'get_all_plugins': 'plugins',
    'get_plugin': 'plugins',
    'get_plugins_with_problems': 'plugins',
    'get_plugins_with_backup': 'plugins',
    'get_plugins_with_updates': 'plugins',
    'get_plugin_dependency_graph': 'plugins',
    'run_groovy_script': 'script_console',
}
CI_GROUPS = frozenset({'jobs', 'builds', 'queue'})


def _parse_selection(selection: str, valid: set[str], *, kind: str) -> set[str]:
    selected = {name.strip() for name in selection.split(',')}
    invalid = selected - valid
    if invalid:
        names = ', '.join(repr(name) if name else '(empty entry)' for name in sorted(invalid))
        choices = ', '.join(sorted(valid))
        raise ValueError(f'Invalid {kind} selection {names}. Valid names are {choices}.')
    return selected


def resolve_toolsets(selection: str | None) -> set[str] | None:
    """Resolve a configured selection to tool names. None allows all tools."""
    if selection is None:
        return None

    selected = _parse_selection(selection, set(TOOL_GROUPS.values()) | {'all', 'ci'}, kind='toolset')
    if 'all' in selected:
        return None
    if 'ci' in selected:
        selected.update(CI_GROUPS)

    return {name for name, group in TOOL_GROUPS.items() if group in selected}


def resolve_enabled_tools(selection: str | None) -> set[str] | None:
    """Resolve an allowlist of individual tools. None places no limit on tool names."""
    if selection is None:
        return None
    return _parse_selection(selection, set(TOOL_GROUPS), kind='tool')

import pytest
from click.testing import CliRunner
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_jenkins import main
from mcp_jenkins.server import JenkinsMCP, mcp
from mcp_jenkins.toolsets import TOOL_GROUPS


@pytest.fixture
def server(mocker, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('JENKINS_TOOLSETS', raising=False)
    instance = JenkinsMCP('mcp-jenkins-toolsets-test', providers=[mcp.local_provider])
    mocker.patch.object(instance, 'run_async', new=mocker.Mock())
    mocker.patch('mcp_jenkins.asyncio')
    mocker.patch('mcp_jenkins.server.mcp', instance)
    return instance


@pytest.mark.asyncio
async def test_toolset_registry_covers_all_registered_tools():
    tools = await mcp.list_tools()

    assert {tool.name for tool in tools} == TOOL_GROUPS.keys()
    assert all(len(tool.tags & {'read', 'write'}) == 1 for tool in tools)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('args', 'groups', 'count'),
    [
        ([], None, 36),
        (['--toolsets', 'all,views'], None, 36),
        (['--read-only'], None, 29),
        (['--toolsets', 'ci'], {'jobs', 'builds', 'queue'}, 16),
        (['--toolsets', 'ci', '--read-only'], {'jobs', 'builds', 'queue'}, 13),
        (['--toolsets', ' ci, artifacts,ci '], {'jobs', 'builds', 'queue', 'artifacts'}, 19),
        (['--toolsets', 'script_console', '--read-only'], set(), 0),
    ],
)
async def test_toolsets_control_mcp_discovery(server, args, groups, count):
    assert CliRunner().invoke(main, args).exit_code == 0

    async with Client(server) as client:
        names = {tool.name for tool in await client.list_tools()}

    registered_tools = await mcp.list_tools()
    expected_names = {
        tool.name
        for tool in registered_tools
        if (groups is None or TOOL_GROUPS[tool.name] in groups) and ('--read-only' not in args or 'read' in tool.tags)
    }
    assert len(names) == count
    assert names == expected_names


@pytest.mark.asyncio
async def test_toolsets_control_mcp_calls(server, mocker):
    mock_jenkins = mocker.Mock()
    mock_jenkins.get_items.return_value = []
    mocker.patch('mcp_jenkins.server.item.jenkins', return_value=mock_jenkins)
    assert CliRunner().invoke(main, ['--toolsets', 'ci', '--read-only']).exit_code == 0

    async with Client(server) as client:
        result = await client.call_tool('get_all_items')
        assert result.is_error is False

        with pytest.raises(ToolError, match='get_item_config'):
            await client.call_tool('get_item_config', {'fullname': 'job1'})
        with pytest.raises(ToolError, match='build_item'):
            await client.call_tool('build_item', {'fullname': 'job1', 'build_type': 'build'})

    mock_jenkins.get_items.assert_called_once_with()
    mock_jenkins.get_item_config.assert_not_called()
    mock_jenkins.build_item.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('env', 'args', 'expected_group'),
    [
        ({}, [], 'views'),
        ({'JENKINS_TOOLSETS': 'nodes'}, [], 'nodes'),
        ({'JENKINS_TOOLSETS': 'nodes'}, ['--toolsets', 'jobs'], 'jobs'),
        ({'JENKINS_TOOLSETS': ''}, [], None),
    ],
)
async def test_toolset_config_precedence(server, tmp_path, env, args, expected_group):
    (tmp_path / '.env').write_text('JENKINS_TOOLSETS=views\n')

    assert CliRunner().invoke(main, args, env=env).exit_code == 0

    assert {tool.name for tool in await server.list_tools()} == {
        name for name, group in TOOL_GROUPS.items() if expected_group is None or group == expected_group
    }


@pytest.mark.parametrize('selection', ['', 'jobs,', 'Jobs', 'all,typo'])
def test_invalid_toolset_selection_stops_startup(server, selection):
    result = CliRunner().invoke(main, ['--toolsets', selection])

    assert result.exit_code == 2
    assert 'Invalid value for --toolsets' in result.output
    assert 'Valid names are all, artifacts, builds, ci' in result.output
    server.run_async.assert_not_called()

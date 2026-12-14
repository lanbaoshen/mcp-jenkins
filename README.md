# MCP Jenkins
![PyPI Version](https://img.shields.io/pypi/v/mcp-jenkins)
[![PyPI Downloads](https://static.pepy.tech/badge/mcp-jenkins)](https://pepy.tech/projects/mcp-jenkins)
[![test](https://github.com/lanbaoshen/mcp-jenkins/actions/workflows/test.yml/badge.svg)](https://github.com/lanbaoshen/mcp-jenkins/actions/workflows/test.yml/badge.svg)
[![codecov](https://codecov.io/gh/lanbaoshen/mcp-jenkins/branch/master/graph/badge.svg)](https://codecov.io/gh/lanbaoshen/mcp-jenkins)
![License](https://img.shields.io/github/license/lanbaoshen/mcp-jenkins)

The Model Context Protocol (MCP) is an open-source implementation that bridges Jenkins with AI language models following Anthropic's MCP specification. This project enables secure, contextual AI interactions with Jenkins tools while maintaining data privacy and security.

## Installation
Choose one of these installation methods:
```
# Using uv (recommended)
pip install uv
uvx mcp-jenkins

# Using pip
pip install mcp-jenkins
mcp-jenkins

# Docker
docker pull ghcr.io/lanbaoshen/mcp-jenkins:latest
docker run -p 9887:9887 --rm ghcr.io/lanbaoshen/mcp-jenkins:latest --transport streamable-http
```

## Line Arguments
When using command line arguments, you can specify the Jenkins server details as follows:

```shell
# Simple streamable-http example
uvx mcp-jenkins --transport streamable-http
```

| Argument                                                     | Description                                                                                                     | Required |
|--------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------|----------|
| `--env-file`                                                 | Path to a `.env` file to load configuration from. See [Environment Variables / .env file](#environment-variables--env-file) below. | No       |
| `--jenkins-url`                                              | The URL of the Jenkins server. (Http app can set it via headers `x-jenkins-url`)                                | No       |
| `--jenkins-username`                                         | The username for Jenkins authentication. (Http app can set it via headers `x-jenkins-username`) Set it together with the password, or leave both unset to access Jenkins anonymously. | No       |
| `--jenkins-password`                                         | The password or API token for Jenkins authentication. (Http app can set it via headers `x-jenkins-password`) Set it together with the username, or leave both unset to access Jenkins anonymously: what the server can then do is decided by the anonymous user's permissions in Jenkins. | No       |
| `--jenkins-timeout`                                          | Timeout for Jenkins API requests in seconds. Default is `5` seconds.                                            | No       |
| `--jenkins-verify-ssl/--no-jenkins-verify-ssl`               | Whether to verify SSL certificates when connecting to Jenkins. Default is to verify.                            | No       |
| `--jenkins-session-singleton/--no-jenkins-session-singleton` | Whether to use a singleton Jenkins client for all requests in the same session. Default is True.                | No       |
| `--read-only`                                                | Whether to enable read-only mode. Default is False                                                              | No       |
| `--toolsets`                                                 | Comma-separated [toolsets](#toolsets) to enable. Defaults to `all`.                                             | No       |
| `--include-tools`                                            | Comma-separated [individual tool names](#individual-tools) to add to selected toolsets.                        | No       |
| `--enabled-tools`                                            | Comma-separated [individual tool names](#individual-tools) to enable.                                          | No       |
| `--transport`                                                | Transport method to use for communication. Options are `stdio`, `sse` or `streamable-http`. Default is `stdio`. | No       |
| `--host`                                                     | Host address for `streamable-http` transport. Default is `0.0.0.0`                                              | No       |
| `--port`                                                     | Port number for `streamable-http` transport. Default is `9887`.                                                 | No       |

## Environment Variables / .env file

Instead of passing credentials on the command line, you can set them as environment variables, or put them in a `.env` file:

```
JENKINS_URL=https://jenkins.example.com
JENKINS_USERNAME=alice
JENKINS_PASSWORD=xxxx
JENKINS_TIMEOUT=5
JENKINS_VERIFY_SSL=true
```

If a `.env` file is present in the current directory (or a parent directory), it is loaded automatically — no flag needed:
```shell
uvx mcp-jenkins --transport streamable-http
```

To load a `.env` file from a specific location, use `--env-file`:
```shell
uvx mcp-jenkins --env-file /path/to/.env --transport streamable-http
```

CLI options take precedence over environment variables, which take precedence over values from the `.env` file.

## Configuration and Usage

### Jetbrains Github Copilot
1. Open Jetbrains Settings
2. Navigate to Github Copilot > MCP > Configure
3. Add the following configuration:
```json
{
  "servers": {
    "my-mcp-server": {
      "type": "stdio",
      "command": "uvx",
      "args": [
        "mcp-jenkins",
        "--jenkins-url=xxx",
        "--jenkins-username=xxx",
        "--jenkins-password=xxx"
      ]
    }
  }
}
```

### VSCode Copilot Chat
1. Create `.vscode` folder with `mcp.json` file in you workspace for local setup or edit `settings.json` trough settings menu.
2. Insert the following configuration:
- SSE mode
```json
{
    "servers": {
        "jenkins": {
            "url": "http://localhost:9887/sse",
            "type": "sse"
        }
    }
}
```
- Streamable-Http mode
```json
{
    "servers": {
        "mcp-jenkins-mcp": {
            "autoApprove": [],
            "disabled": false,
            "timeout": 60,
            "type": "streamableHttp",
            "url": "http://localhost:9887/mcp"
        }
    }
}
```

Run the Jenkins MCP server with the following command:
```shell
uvx mcp-jenkins \
  --jenkins-url xxx \
  --jenkins-username xxx  \
  --jenkins-password xxx \
  --transport sse
```

## Health Check Endpoint

When running with `--transport streamable-http` or `--transport sse`, the server exposes a plain HTTP liveness endpoint:

```
GET /healthz  ->  200 OK
```

It always returns `200` and bypasses the `x-jenkins-*` auth headers, so it is safe to use directly as a Kubernetes liveness/readiness probe without any Jenkins credentials. Example probe:

```yaml
livenessProbe:
  httpGet:
    path: /healthz
    port: 9887
  initialDelaySeconds: 5
  periodSeconds: 10
```

Note: this is a liveness check only — it does not verify connectivity to the upstream Jenkins server.

## Toolsets

Select toolsets to reduce the tool definitions sent to MCP clients. `ci` enables `jobs,builds,queue`
(16 tools). Add `--read-only` to restrict the selection to read tools (13 in `ci`).

```shell
uvx mcp-jenkins --toolsets ci,artifacts --read-only
JENKINS_TOOLSETS=ci uvx mcp-jenkins --transport streamable-http
```

`JENKINS_TOOLSETS` can also be set in `.env`. If neither the CLI nor `JENKINS_TOOLSETS` supplies a
selection, the server uses `all` and enables every toolset. Names are case-sensitive, and invalid
entries cause a startup error. The selection applies to tool discovery and tool calls on every transport.

### Individual Tools

Use `--enabled-tools` or `JENKINS_ENABLED_TOOLS` to select exact names from [Available Tools](#available-tools).
The flag takes precedence over the environment variable, which can also be set in `.env`. Names are
case-sensitive. Surrounding whitespace and duplicate names are ignored, and unknown names or empty
list entries cause a startup error. An unset or empty environment variable applies no per-tool filter.

```shell
uvx mcp-jenkins --enabled-tools get_build,get_build_console_output
JENKINS_ENABLED_TOOLS=get_build,stop_build uvx mcp-jenkins --toolsets ci --read-only
```

The second example exposes only `get_build`. Filters with no tools in common expose an empty tool list.

To add individual tools to selected toolsets, use `--include-tools` or `JENKINS_INCLUDE_TOOLS`.
This uses the same name validation and configuration precedence as `--enabled-tools`.

```shell
uvx mcp-jenkins --toolsets builds --include-tools get_queue_item --read-only
```

This exposes the read tools in `builds` plus `get_queue_item`. The server adds the named tools to the
selected toolsets first, then applies `--enabled-tools` and `--read-only` to both discovery and calls.
If the base selection is `all` or no toolsets are specified, it already includes every tool name.

## Available Tools

| Toolset | Tool | Description |
| --- | --- | --- |
| `jobs` | `get_all_items` | Get all items in Jenkins. |
| `jobs` | `get_item` | Get a specific item by name. |
| `jobs` | `query_items` | Query items based on pattern. |
| `jobs` | `get_item_parameters` | Get the parameters of a specific item. |
| `builds` | `build_item` | Build a item. |
| `builds` | `get_running_builds` | Get all currently running builds in Jenkins. |
| `builds` | `get_build` | Get a specific build by job name and build number. |
| `builds` | `get_build_scripts` | Get scripts associated with a specific build. |
| `builds` | `get_build_console_output` | Get the console output of a specific build. |
| `builds` | `get_build_parameters` | Get the parameters of a specific build. |
| `builds` | `get_build_test_report` | Get the test report of a specific build. |
| `builds` | `get_build_test_failures` | Get the failing tests of a specific build. |
| `builds` | `stop_build` | Stop a specific build by job name and build number. |
| `queue` | `get_all_queue_items` | Get all queue items in Jenkins. |
| `queue` | `get_queue_item` | Get a specific queue item by ID. |
| `queue` | `cancel_queue_item` | Cancel a specific queue item by ID. |
| `artifacts` | `get_all_build_artifacts` | List the artifacts of a specific build. |
| `artifacts` | `get_build_artifact` | Download an artifact from a specific build. |
| `artifacts` | `get_build_artifact_url` | Get the direct URL of an artifact from a specific build. |
| `pipeline_inputs` | `get_pending_inputs` | Get the pending input steps of a build paused for input. |
| `pipeline_inputs` | `submit_input` | Proceed with or abort a pipeline input step of a build. |
| `job_config` | `get_item_config` | Get the configuration of a specific item. |
| `job_config` | `set_item_config` | Set the configuration of a specific item. |
| `nodes` | `get_all_nodes` | Get all nodes in Jenkins. |
| `nodes` | `get_node` | Get a specific node by name. |
| `nodes` | `get_node_config` | Get the configuration of a specific node. |
| `nodes` | `set_node_config` | Set the configuration of a specific node. |
| `views` | `get_all_views` | Get the configuration of a specific view. |
| `views` | `get_view` | Get a specific view by name. |
| `plugins` | `get_all_plugins` | Get all installed plugins. |
| `plugins` | `get_plugin` | Get a specific plugin by short name. |
| `plugins` | `get_plugins_with_problems` | Get plugins with problems (missing dependencies, version mismatch, etc.). |
| `plugins` | `get_plugins_with_backup` | Get plugins that can be downgraded. |
| `plugins` | `get_plugins_with_updates` | Get plugins that have available updates. |
| `plugins` | `get_plugin_dependency_graph` | Get dependency graph for a plugin in Graphviz format. |
| `script_console` | `run_groovy_script` | Execute an arbitrary Groovy script on Jenkins. |

Note: `get_pending_inputs` reads the `wfapi` endpoint served by the `pipeline-rest-api` plugin (bundled with
`pipeline-stage-view`). `submit_input` only needs that plugin when `input_id` is omitted — pass `input_id`
explicitly and it works on any Jenkins with the `pipeline-input-step` plugin.

## Contributing
[CONTRIBUTING.md](CONTRIBUTING.md)

## License
Licensed under MIT - see [LICENSE](LICENSE) file. This is not an official Jenkins product.

## Star History
[![Star History Chart](https://api.star-history.com/svg?repos=lanbaoshen/mcp-jenkins&type=Date)](https://www.star-history.com/#lanbaoshen/mcp-jenkins&Date)

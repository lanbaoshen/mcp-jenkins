import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastmcp import Context, FastMCP
from fastmcp.server.dependencies import get_http_request
from loguru import logger
from pydantic import BaseModel, ConfigDict

from mcp_jenkins.jenkins import Jenkins


class LifespanContext(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    jenkins_url: str | None
    jenkins_username: str | None
    jenkins_password: str | None
    jenkins_timeout: int = 5
    jenkins_verify_ssl: bool = True

    jenkins_session_singleton: bool = True
    jenkins_forward_bearer: bool = False


@asynccontextmanager
async def lifespan(app: FastMCP[LifespanContext]) -> AsyncIterator['LifespanContext']:
    jenkins_url = os.getenv('jenkins_url')
    jenkins_username = os.getenv('jenkins_username')
    jenkins_password = os.getenv('jenkins_password')

    jenkins_timeout = int(os.getenv('jenkins_timeout', '5'))
    jenkins_verify_ssl = os.getenv('jenkins_verify_ssl', 'true').lower() == 'true'
    jenkins_session_singleton = os.getenv('jenkins_session_singleton', 'true').lower() == 'true'
    jenkins_forward_bearer = os.getenv('jenkins_forward_bearer', 'false').lower() == 'true'

    yield LifespanContext(
        jenkins_url=jenkins_url,
        jenkins_username=jenkins_username,
        jenkins_password=jenkins_password,
        jenkins_timeout=jenkins_timeout,
        jenkins_verify_ssl=jenkins_verify_ssl,
        jenkins_session_singleton=jenkins_session_singleton,
        jenkins_forward_bearer=jenkins_forward_bearer,
    )


def _bearer_client(ctx: Context) -> Jenkins | None:
    """Client for the caller's own bearer token, or None when forwarding is off or no token came."""
    config = ctx.request_context.lifespan_context
    if not config.jenkins_forward_bearer or not config.jenkins_url:
        return None
    try:
        token = getattr(get_http_request().state, 'jenkins_token', None)
    except RuntimeError:
        return None
    if not token:
        return None
    # Never cached: a refreshed token, or another user's, must not reuse an earlier client.
    # The URL comes only from the server's own setting, so a caller can't send the token elsewhere.
    return Jenkins(
        url=config.jenkins_url,
        token=token,
        timeout=config.jenkins_timeout,
        verify_ssl=config.jenkins_verify_ssl,
    )


def jenkins(ctx: Context) -> Jenkins:
    if client := _bearer_client(ctx):
        return client

    if ctx.request_context.lifespan_context.jenkins_session_singleton and getattr(ctx.session, 'jenkins', None):
        return ctx.session.jenkins

    jenkins_url = ctx.request_context.lifespan_context.jenkins_url
    jenkins_username = ctx.request_context.lifespan_context.jenkins_username
    jenkins_password = ctx.request_context.lifespan_context.jenkins_password

    jenkins_timeout = ctx.request_context.lifespan_context.jenkins_timeout
    jenkins_verify_ssl = ctx.request_context.lifespan_context.jenkins_verify_ssl

    try:
        requests = get_http_request()

        jenkins_url = getattr(requests.state, 'jenkins_url', None) or jenkins_url
        jenkins_username = getattr(requests.state, 'jenkins_username', None) or jenkins_username
        jenkins_password = getattr(requests.state, 'jenkins_password', None) or jenkins_password

        logger.debug(f'Retrieved Jenkins auth from request state - url: {jenkins_url}, username: {jenkins_username}')
    except RuntimeError as e:
        logger.debug(f'No HTTP request context available, falling back to environment variables: {e}')
    except Exception as e:  # noqa: BLE001
        logger.error(
            f'Unexpected error retrieving Jenkins auth from request, falling back to environment variables: {e}'
        )

    # Checked on the merged values: e.g. username from env and password from a header is a valid pair.
    # Exactly one of username/password is almost always a config typo, so it fails instead of going anonymous.
    if not jenkins_url or bool(jenkins_username) != bool(jenkins_password):
        msg = (
            'Jenkins connection details are incomplete: the URL is required, '
            'and username and password must be provided together or not at all. '
            'Please provide them via x-jenkins-* headers '
            'or CLI arguments (--jenkins-url, --jenkins-username, --jenkins-password).'
        )
        raise ValueError(msg)

    if not jenkins_username:
        logger.info(f'No Jenkins credentials provided, accessing {jenkins_url} anonymously')

    logger.info(
        f'Creating Jenkins client with url: '
        f'{jenkins_url}, username: {jenkins_username}, timeout: {jenkins_timeout}, verify_ssl: {jenkins_verify_ssl}'
    )

    ctx.session.jenkins = Jenkins(
        url=jenkins_url,
        username=jenkins_username,
        password=jenkins_password,
        timeout=jenkins_timeout,
        verify_ssl=jenkins_verify_ssl,
    )

    return ctx.session.jenkins

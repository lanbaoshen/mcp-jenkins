import pytest

from mcp_jenkins.core import AuthMiddleware


class TestAuthMiddleware:
    @pytest.mark.asyncio
    async def test_call(self, mocker):
        mock_app, mock_receive, mock_send = (
            mocker.AsyncMock(),
            mocker.AsyncMock(),
            mocker.AsyncMock(),
        )
        middleware = AuthMiddleware(mock_app)

        scope = {
            'type': 'http',
            'headers': [
                (b'x-jenkins-url', b'https://jenkins.example.com'),
                (b'x-jenkins-username', b'username'),
                (b'x-jenkins-password', b'password'),
            ],
        }

        await middleware(scope, mock_receive, mock_send)

        mock_app.assert_called_once_with(
            {
                'type': 'http',
                'headers': [
                    (b'x-jenkins-url', b'https://jenkins.example.com'),
                    (b'x-jenkins-username', b'username'),
                    (b'x-jenkins-password', b'password'),
                ],
                'state': {
                    'jenkins_url': 'https://jenkins.example.com',
                    'jenkins_username': 'username',
                    'jenkins_password': 'password',
                    'jenkins_token': None,
                },
            },
            mock_receive,
            mock_send,
        )

    @pytest.mark.asyncio
    async def test_call_missing_headers(self, mocker):
        mock_app, mock_receive, mock_send = (
            mocker.AsyncMock(),
            mocker.AsyncMock(),
            mocker.AsyncMock(),
        )
        middleware = AuthMiddleware(mock_app)

        scope = {
            'type': 'http',
        }

        await middleware(scope, mock_receive, mock_send)

        mock_app.assert_called_once_with(
            {
                'type': 'http',
                'state': {
                    'jenkins_url': None,
                    'jenkins_username': None,
                    'jenkins_password': None,
                    'jenkins_token': None,
                },
            },
            mock_receive,
            mock_send,
        )

    @pytest.mark.asyncio
    async def test_call_non_http(self, mocker):
        mock_app, mock_receive, mock_send = (
            mocker.AsyncMock(),
            mocker.AsyncMock(),
            mocker.AsyncMock(),
        )
        middleware = AuthMiddleware(mock_app)

        scope = {
            'type': 'websocket',
        }

        await middleware(scope, mock_receive, mock_send)

        mock_app.assert_called_once_with(scope, mock_receive, mock_send)

    @pytest.mark.asyncio
    async def test_call_healthz_bypass(self, mocker):
        mock_app, mock_receive, mock_send = (
            mocker.AsyncMock(),
            mocker.AsyncMock(),
            mocker.AsyncMock(),
        )
        middleware = AuthMiddleware(mock_app)

        scope = {
            'type': 'http',
            'path': '/healthz',
        }

        await middleware(scope, mock_receive, mock_send)

        mock_app.assert_called_once_with(scope, mock_receive, mock_send)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ('header', 'token'),
        [(b'Bearer user-token', 'user-token'), (b'bearer user-token', 'user-token'), (b'Basic dXNlcjpwYXNz', None)],
    )
    async def test_call_authorization_header(self, mocker, header, token):
        mock_app = mocker.AsyncMock()

        await AuthMiddleware(mock_app)(
            {'type': 'http', 'headers': [(b'authorization', header)]}, mocker.AsyncMock(), mocker.AsyncMock()
        )

        assert mock_app.call_args.args[0]['state']['jenkins_token'] == token

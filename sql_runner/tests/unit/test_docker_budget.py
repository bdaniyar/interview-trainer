from unittest.mock import patch

from sql_runner.app.config import Settings
from sql_runner.app.docker_backend import DockerBackend


def test_cold_docker_creation_can_use_the_provisioning_budget():
    settings = Settings(provision_seconds=17)
    with patch("sql_runner.app.docker_backend.docker.from_env") as factory:
        backend = DockerBackend(settings)
        factory.assert_called_once_with(timeout=17)
        assert backend.settings.query_seconds == 5
        backend.pool.shutdown()

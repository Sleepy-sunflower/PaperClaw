"""Scenario: The development stack stays isolated."""

from urllib.parse import urlsplit
import socket

import pytest

from tests.gate_database import temporary_database
from tools.benchmark import local_api


def test_failed_measurement_closes_dedicated_api_and_database():
    with pytest.raises(RuntimeError, match="stop measurement"):
        with temporary_database() as database, local_api(database) as client:
            api_port = client.base_url.port
            database_port = urlsplit(database).port
            assert client.get("/health").status_code == 200
            raise RuntimeError("stop measurement")
    for port in (api_port, database_port):
        with socket.socket() as probe:
            probe.settimeout(2)
            assert probe.connect_ex(("127.0.0.1", port)) != 0

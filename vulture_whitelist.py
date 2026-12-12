from unittest.mock import Mock

from tests.ru.hse.client.TestServerClientSystem import TestServerClientSystem

# unittest.mock reads these attributes when a configured mock is called.
mock = Mock()
mock.return_value
mock.side_effect

# Pytest invokes this autouse fixture without an explicit Python call.
TestServerClientSystem.server_for_tests

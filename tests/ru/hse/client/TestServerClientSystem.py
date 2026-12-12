import os
import socket
import time
from pathlib import Path
from secrets import token_hex
from shutil import which

# The local integration fixture launches the repository's Java server.
from subprocess import PIPE, Popen, TimeoutExpired  # nosec B404

import pytest

from ru.hse.client.Client import Client


def _wait_port(host: str, port: int, timeout_s: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        java = which("java")
        if java is None:
            pytest.fail("The local integration server requires Java on PATH")

        # An absolute executable and fixed arguments launch the local JAR without a shell.
        with Popen(  # nosec B603
            [str(Path(java).resolve(strict=True)), "-jar", str(jar_path)],
            cwd=server_dir,
            stdin=PIPE,
            text=True,
        ) as process:
            try:
                _wait_port("127.0.0.1", 7000, timeout_s=12)
                yield "local-server"
            finally:
                try:
                    process.communicate("stop\n", timeout=5)
                except TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except TimeoutExpired:
                        process.kill()
                        process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        #arrange
        login = f"loginRegisterCorrect_{token_hex(8)}"
        password = token_hex(16)

        #act
        account = self.client.register(login, password)

        #assert
        assert account is not None
        assert account.active_session

        self.client.logout(account)

    def test_client_login_success(self):
        #arrange
        login = f"loginCorrectForRelogin_{token_hex(8)}"
        password = token_hex(16)
        account = self.client.register(login, password)
        self.client.logout(account)

        #act
        account = self.client.login(login, password)

        #assert
        assert account is not None
        assert account.active_session

        self.client.logout(account)

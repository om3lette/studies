import os
import time
from pathlib import Path
from secrets import token_hex
from shutil import which

# The local integration fixture launches the repository's Java server.
from subprocess import PIPE, Popen, TimeoutExpired  # nosec B404

import pytest

from ru.hse.client.Client import Client


def _wait_for_server(process: Popen, log_path: Path, timeout_s: float = 12.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if (exit_code := process.poll()) is not None:
            pytest.fail(f"Java server exited with code {exit_code} during startup")
        if "Server is running on http://localhost:7000" in log_path.read_text(
            encoding="utf-8", errors="replace"
        ):
            return
        time.sleep(0.1)
    pytest.fail(f"Java server did not report readiness within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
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

        server_work_dir = tmp_path_factory.mktemp("java-server")
        log_path = server_work_dir / "stdout.log"

        # An absolute executable and fixed arguments launch the local JAR without a shell.
        with (
            log_path.open("wb") as server_log,
            Popen(  # nosec B603
                [str(Path(java).resolve(strict=True)), "-jar", str(jar_path)],
                cwd=server_work_dir,
                stdin=PIPE,
                stdout=server_log,
                text=True,
            ) as process,
        ):
            try:
                # The JAR prints its readiness message after registering all routes.
                _wait_for_server(process, log_path)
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
                print(log_path.read_text(encoding="utf-8", errors="replace"), end="")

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
        assert account.active_session is not None

        assert self.client.logout(account)

    def test_client_login_success(self):
        #arrange
        login = f"loginCorrectForRelogin_{token_hex(8)}"
        password = token_hex(16)
        account = self.client.register(login, password)
        assert self.client.logout(account)

        #act
        account = self.client.login(login, password)

        #assert
        assert account is not None
        assert account.active_session is not None

        assert self.client.logout(account)

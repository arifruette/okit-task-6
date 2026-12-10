import os
import shutil
import socket
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_port(process, log_path):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with socket.create_connection(("127.0.0.1", 7000), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    log = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Local Java server did not start on port 7000\n{log}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        if os.getenv("SERVER_URL"):
            yield
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        java = shutil.which("java")
        if java is None:
            pytest.fail("JDK 17 is required for the local server")
        server_dir = tmp_path_factory.mktemp("server")
        log_path = server_dir / "server.log"
        with log_path.open("w", encoding="utf-8") as log, Popen(
            [java, "-jar", str(jar_path)],
            cwd=server_dir,
            stdin=PIPE,
            stdout=log,
            stderr=STDOUT,
            text=True,
        ) as process:
            try:
                _wait_port(process, log_path)
                yield
            finally:
                self._stop_server(process)

    @staticmethod
    def _stop_server(process):
        if process.poll() is not None:
            return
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
        self.client = Client(os.getenv("SERVER_URL") or "http://127.0.0.1:7000", None)

    def test_client_register_success(self):
        login = f"register_{uuid4().hex[:12]}"
        account = self.client.register(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex[:12]}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert self.client.logout(account)

        account = self.client.login(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)

    def test_client_balance_operations(self):
        login = f"balance_{uuid4().hex[:12]}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        try:
            start = self.client.get_balance(account)
            assert self.client.deposit(account, 20.0) == start + 20
            assert self.client.withdraw(account, 5.0) == start + 15
            assert self.client.get_balance(account) == start + 15
        finally:
            self.client.logout(account)

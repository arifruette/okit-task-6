import os
import re
import shutil
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_server(process, log_path):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and process.poll() is None:
        log = log_path.read_text(encoding="utf-8", errors="replace")
        address = re.search(r"Listening on http://localhost:(\d+)/", log)
        if address and "Enter stop to stop a server:" in log:
            return f"http://127.0.0.1:{address[1]}"
        time.sleep(0.1)
    log = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Local Java server did not become ready\n{log}")


class TestServerClientSystem:
    @pytest.fixture(scope="module")
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield server_url
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        java = shutil.which("java")
        if java is None:
            pytest.fail("JDK 17 is required for the local server")
        server_dir = tmp_path_factory.mktemp("server")
        log_path = server_dir / "server.log"
        with log_path.open("w", encoding="utf-8") as log, Popen(
            [java, "-jar", str(jar_path), "0"],
            cwd=server_dir,
            stdin=PIPE,
            stdout=log,
            stderr=STDOUT,
            text=True,
        ) as process:
            try:
                yield _wait_server(process, log_path)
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

    @pytest.fixture
    def client(self, server_for_tests, monkeypatch):
        if not os.getenv("SERVER_URL"):
            no_proxy = os.getenv("no_proxy") or os.getenv("NO_PROXY")
            exclusions = f"{no_proxy},127.0.0.1" if no_proxy else "127.0.0.1"
            monkeypatch.setenv("no_proxy", exclusions)
        return Client(server_for_tests, None)

    def test_client_register_success(self, client):
        login = f"register_{uuid4().hex[:12]}"
        account = client.register(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert client.logout(account)

    def test_client_login_success(self, client):
        login = f"relogin_{uuid4().hex[:12]}"
        account = client.register(login, "somePassword")
        assert account is not None
        assert client.logout(account)

        account = client.login(login, "somePassword")

        assert account is not None
        assert account.active_session is not None
        assert client.logout(account)

    def test_client_balance_operations(self, client):
        login = f"balance_{uuid4().hex[:12]}"
        account = client.register(login, "somePassword")
        assert account is not None
        try:
            start = client.get_balance(account)
            assert client.deposit(account, 20.0) == start + 20
            assert client.withdraw(account, 5.0) == start + 15
            assert client.get_balance(account) == start + 15
        finally:
            client.logout(account)

import re
import shutil

# Used only for the validated ICMP check below.
import subprocess  # nosec B404
import sys
from ipaddress import ip_address

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

_REQUEST_TIMEOUT = 10
_HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str) -> None:
        self.connection_uri = url

    def _post(self, path: str, data: dict[str, str | int | float]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}{path}", json=data, timeout=_REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except (requests.ConnectionError, requests.Timeout) as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except requests.RequestException as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit", {"login": login, "session": session, "amount": balance}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )

    def ping(self, host: str, retry_count: int) -> bool:
        if not self._valid_ping_host(host):
            return False
        executable = shutil.which("ping")
        if executable is None:
            return False
        count_option = "-n" if sys.platform == "win32" else "-c"
        command = [executable, count_option, "1", host]
        return any(self._ping_once(command) for _ in range(max(1, retry_count)))

    @staticmethod
    def _ping_once(command: list[str]) -> bool:
        try:
            # A resolved executable receives the validated host as one argument.
            result = subprocess.run(command, timeout=3)  # nosec B603
        except (subprocess.TimeoutExpired, OSError):
            return False
        return result.returncode == 0

    @staticmethod
    def _valid_ping_host(host: str) -> bool:
        # A scoped IPv6 address may contain arbitrary text after "%".
        if "%" in host:
            return False
        try:
            ip_address(host)
        except ValueError:
            name = host.removesuffix(".")
            return len(name) <= 253 and all(
                _HOST_LABEL.fullmatch(label) for label in name.split(".")
            )
        return True

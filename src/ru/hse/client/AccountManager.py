from collections import deque
from collections.abc import Callable
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse

_COMMON_ERRORS = (OperationResponse.CONNECTION_ERROR, OperationResponse.UNDEFINED_ERROR)
_LOGIN_ERRORS = (
    *_COMMON_ERRORS,
    OperationResponse.NO_USER_INCORRECT_PASSWORD,
    OperationResponse.ALREADY_LOGGED,
)
_LOGOUT_CODES = (
    OperationResponse.SUCCEED,
    *_COMMON_ERRORS,
    OperationResponse.NOT_LOGGED,
    OperationResponse.INCORRECT_SESSION,
)


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ) -> None:
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(OperationResponse.ALREADY_INITIATED_RESPONSE)
        if not auth_source or not data_source:
            raise OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(
            login,
            password,
            self.call_register,
            (*_COMMON_ERRORS, OperationResponse.ALREADY_LOGGED),
            registering=True,
        )

    def login(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(login, password, self.call_login, _LOGIN_ERRORS)

    def _authenticate(
        self,
        login: str | None,
        password: str | None,
        operation: Callable[[str, str], OperationResponse],
        errors: tuple[int, ...],
        *,
        registering: bool = False,
    ) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self.register_exception(
                OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
            )
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self._record_duplicate_account(active_account, registering)
                return None

            response = operation(login, encoded)
            if response.code == OperationResponse.SUCCEED and isinstance(
                response.body, Account
            ):
                self.active_accounts[login] = response.body
                return response.body
            self.register_exception(
                OperationException(
                    self._checked_response(
                        response, (*errors, OperationResponse.INCORRECT_RESPONSE)
                    )
                )
            )
            return None

    def _record_duplicate_account(self, account: Account, registering: bool) -> None:
        if registering:
            response = OperationResponse.ALREADY_INITIATED_RESPONSE
        else:
            response = OperationResponse(
                OperationResponse.ALREADY_LOGGED, account.active_session
            )
        self.register_exception(OperationException(response))

    def call_register(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        response = auth_source.register(login, password)
        errors = (*_COMMON_ERRORS, OperationResponse.ALREADY_INITIATED)
        return self._account_response(login, response, errors)

    def call_login(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        response = auth_source.login(login, password)
        return self._account_response(login, response, _LOGIN_ERRORS)

    def _account_response(
        self,
        login: str,
        response: OperationResponse,
        errors: tuple[int, ...],
    ) -> OperationResponse:
        if response.code != OperationResponse.SUCCEED:
            return self._checked_response(response, errors)
        session = response.body
        if not isinstance(session, int):
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    @staticmethod
    def _checked_response(
        response: OperationResponse, accepted_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code in accepted_codes:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        session = account.get_active_session()
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = auth_source.logout(account.get_login(), session)
        return self._checked_response(response, _LOGOUT_CODES)

    def logout(self, account: Account | None) -> bool:
        if not account or not account.get_login():
            self.register_exception(
                OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
            )
            return False
        login = account.get_login()
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is None:
                self.register_exception(
                    OperationException(OperationResponse.NOT_LOGGED_RESPONSE)
                )
                return False
            response = self.call_logout(active_account)
            if response.code == OperationResponse.SUCCEED:
                del self.active_accounts[login]
                return True
            self.register_exception(OperationException(response))
            return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)

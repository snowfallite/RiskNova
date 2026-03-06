from t_tech.invest import AsyncClient
from t_tech.invest.constants import INVEST_GRPC_API, INVEST_GRPC_API_SANDBOX


class TInvestClientFactory:
    def __init__(self, token: str, use_sandbox: bool = True):
        self._token = token
        self._use_sandbox = use_sandbox

    @property
    def target(self) -> str:
        return INVEST_GRPC_API_SANDBOX if self._use_sandbox else INVEST_GRPC_API

    def create_client(self) -> AsyncClient:
        return AsyncClient(token=self._token, target=self.target)

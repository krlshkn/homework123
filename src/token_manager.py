import time
import threading
import httpx

from src.schemas import GigaTokenManangerSchema
from src.config import settings
from src.sys import Singleton


class GigaTokenManager(metaclass=Singleton):
    def __init__(
        self,
        auth_key=settings.api_key,
        url=settings.giga_auth_url,
        ruid=settings.giga_ruid,
    ):
        self.auth_key = auth_key
        self.url = url
        self.ruid = ruid

        self.http_client = httpx.Client(
            verify=False,
            timeout=httpx.Timeout(30.0, connect=10.0),
        )

        self.access_secret = None
        self._refresh_lock = threading.Lock()

    def _will_expire_in(self, seconds: int = 120) -> bool:
        if not self.access_secret:
            return True

        now_ms = int(time.time() * 1000)
        return (self.access_secret.expires_at - now_ms) <= seconds * 1000

    def refresh_access_token(self):
        """Принудительно получает новый токен авторизации."""
        with self._refresh_lock:
            resp = self.http_client.post(
                self.url,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "RqUID": str(self.ruid),
                    "Authorization": f"Basic {self.auth_key}",
                },
                data={"scope": "GIGACHAT_API_PERS"},
            )

            resp.raise_for_status()
            self.access_secret = GigaTokenManangerSchema(**resp.json())

            return self.access_secret.access_token

    def get_access_token(self):
        if self._will_expire_in():
            return self.refresh_access_token()

        return self.access_secret.access_token
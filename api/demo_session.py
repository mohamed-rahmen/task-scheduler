"""Signed anonymous session tokens; no client-chosen owner identifiers."""
import hashlib
import hmac
import secrets
import time

COOKIE = "__Host-taskflow-demo"
SESSION_SECONDS = 24 * 60 * 60


class DemoSession:
    def __init__(self, secret: str):
        if len(secret) < 32:
            raise ValueError("TASKFLOW_DEMO_SECRET must contain at least 32 characters")
        self.secret = secret.encode()

    def _sign(self, value: str) -> str:
        return hmac.new(self.secret, value.encode(), hashlib.sha256).hexdigest()

    def create(self) -> str:
        value = f"{secrets.token_hex(32)}.{int(time.time())}"
        return value + "." + self._sign(value)

    def owner(self, token: str | None) -> str | None:
        if not token or len(token) > 150:
            return None
        try:
            nonce, issued, signature = token.split(".")
            if len(nonce) != 64 or len(signature) != 64:
                return None
            age = time.time() - int(issued)
            if not 0 <= age <= SESSION_SECONDS:
                return None
            if not hmac.compare_digest(self._sign(nonce + "." + issued), signature):
                return None
            return self._sign("owner:" + nonce)
        except (ValueError, TypeError):
            return None

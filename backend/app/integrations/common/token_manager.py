class TokenManager:
    def __init__(self):
        self._store = {}

    def save(self, provider: str, token: dict):
        self._store[provider] = token

    def get(self, provider: str):
        return self._store.get(provider)

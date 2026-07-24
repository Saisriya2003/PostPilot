class InMemoryRepo:
    def __init__(self):
        self._data = {"posts": [], "users": []}
        self._counters = {"posts": 1, "users": 1}

    def create(self, collection: str, payload: dict):
        _id = self._counters.get(collection, 1)
        item = {"id": _id, **payload}
        self._data.setdefault(collection, []).append(item)
        self._counters[collection] = _id + 1
        return item

    def list(self, collection: str):
        return self._data.get(collection, [])

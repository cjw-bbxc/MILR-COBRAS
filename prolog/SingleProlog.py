import threading


def Singleton(cls):
    _instance = {}
    _lock = threading.Lock()

    def _singleton(*args, **kwargs):
        with _lock:
            if cls not in _instance:
                _instance[cls] = cls(*args, **kwargs)
            return _instance[cls]

    return _singleton

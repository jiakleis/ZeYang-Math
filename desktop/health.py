from __future__ import annotations

import json
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen


def health_check(host: str, port: int, timeout_seconds: float = 1.0) -> bool:
    url = f"http://{host}:{port}/api/v1/health"
    try:
        with urlopen(url, timeout=timeout_seconds) as response:  # noqa: S310
            if response.status != 200:
                return False
            body = json.loads(response.read().decode("utf-8"))
            return body.get("success") is True and body.get("data", {}).get("status") == "ok"
    except (OSError, URLError, ValueError, json.JSONDecodeError):
        return False


def wait_for_health(
    host: str,
    port: int,
    *,
    timeout_seconds: float,
    poll_interval_seconds: float,
) -> bool:
    deadline = monotonic() + timeout_seconds
    while monotonic() < deadline:
        if health_check(host, port):
            return True
        sleep(poll_interval_seconds)
    return False

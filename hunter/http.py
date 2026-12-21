import json
import time
import urllib.error
import urllib.parse
import urllib.request


class ApiError(Exception):
    def __init__(self, status: int, body: str, url: str):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status = status
        self.body = body


def get_json(url: str, params: dict | None = None, timeout: int = 90, retries: int = 2, headers_out: dict | None = None):
    if params:
        url = f"{url}?{urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})}"
    req = urllib.request.Request(url, headers={"User-Agent": "mx5-hunter/1.0", "Accept": "application/json"})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if headers_out is not None:
                    headers_out.update({k.lower(): v for k, v in r.headers.items()})
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code == 429 and "rate limit" in body.lower() and attempt < retries:
                time.sleep(2)
                continue
            raise ApiError(e.code, body, url.split("api_key=")[0]) from None
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(3)
                continue
            raise

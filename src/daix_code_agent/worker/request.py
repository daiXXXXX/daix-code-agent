import json
import os
from urllib.request import Request, urlopen

# api 封装
def post_json(path: str, data: dict[str, object]) -> None:
    base_url = os.getenv("GO_API_BASE_URL") or "http://127.0.0.1:8080"
    request = Request(
        f"{base_url.rstrip('/')}/{path.lstrip('/')}",
        method="POST",
        data=json.dumps(data, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=2):
        pass

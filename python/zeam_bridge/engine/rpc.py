import http.client
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

from .core import Address, Hex, Num


class RpcError(RuntimeError):
    def __init__(self, message, rpc_code=None, rpc_data=None):
        super().__init__(message)
        self.rpc_code = rpc_code
        self.rpc_data = rpc_data


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)
USER_AGENT = "zeam-bridge"


def post_json(url, body, timeout, headers=None, method="POST"):
    data = None if body is None else (body if isinstance(body, bytes) else body.encode())
    hdrs = {"accept": "application/json", "user-agent": USER_AGENT, **({"content-type": "application/json"} if data else {}), **(headers or {})}
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, e.read()


class Rpc:
    def __init__(self, url, timeout=10, connect_timeout=5):
        if not re.match(r"^https?://", str(url), re.I):
            raise ValueError("an RPC URL starts with http:// or https://")
        self.url = url
        self.timeout = float(timeout)
        self.connect_timeout = float(connect_timeout)
        self._id = 0
        self._local = threading.local()

    def _drop(self):
        conn = getattr(self._local, "conn", None)
        self._local.conn = None
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    def _post(self, body):
        parts = urllib.parse.urlsplit(self.url)
        target = (parts.path or "/") + (("?" + parts.query) if parts.query else "")
        headers = {"accept": "application/json", "user-agent": USER_AGENT, "content-type": "application/json"}
        data = body.encode()
        for attempt in (0, 1):
            conn = getattr(self._local, "conn", None)
            reused = conn is not None
            if conn is None:
                factory = http.client.HTTPSConnection if parts.scheme.lower() == "https" else http.client.HTTPConnection
                conn = factory(parts.hostname, parts.port, timeout=self.timeout)
                self._local.conn = conn
            try:
                conn.request("POST", target, data, headers)
                reply = conn.getresponse()
                raw = reply.read()
            except (http.client.HTTPException, OSError):
                self._drop()
                if reused and attempt == 0:
                    continue
                raise
            if (reply.getheader("connection") or "").lower() == "close":
                self._drop()
            return reply.status, raw

    def call(self, method, params=()):
        self._id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method, "params": list(params)})
        try:
            status, raw = self._post(body)
        except Exception as e:
            raise RpcError(f"RPC request failed: {e}")
        if status < 200 or status >= 300:
            raise RpcError(f"RPC answered HTTP {status}")
        try:
            reply = json.loads(raw)
        except ValueError:
            reply = None
        if not isinstance(reply, dict):
            raise RpcError(f"{method}: the RPC answered with something that is not JSON")
        if reply.get("error") is not None:
            e = reply["error"] if isinstance(reply["error"], dict) else {}
            raise RpcError(f"{method}: " + str(e.get("message") or "RPC error"), e.get("code"), e.get("data"))
        if "result" not in reply:
            raise RpcError(f"{method}: the RPC answer has no result")
        return reply["result"]

    def chain_id(self):
        return int(Num.dec(self.call("eth_chainId")))

    def eth_call(self, to, data, block="latest", sender=None):
        tx = {"to": Address.checksum(to), "data": Hex.lower(data)}
        if sender is not None:
            tx["from"] = Address.checksum(sender)
        return self.call("eth_call", [tx, block])

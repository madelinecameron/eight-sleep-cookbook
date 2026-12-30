import json
import urllib.error
import urllib.request
import uuid

PROTOCOL = "2025-06-18"


class ToolError(Exception):
    pass


def request(method, url, headers, body, timeout):
    """Send JSON, return (status, lower-cased headers, body text)."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    for key, value in headers.items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, headers, resp.read().decode()
    except urllib.error.HTTPError as e:
        raise ToolError(f"HTTP {e.code}") from None


def message(headers, text):
    """The JSON-RPC reply in a response body, or None when there is none."""
    if not text.strip():
        return None
    if "text/event-stream" not in headers.get("content-type", ""):
        return json.loads(text)
    for line in text.splitlines():
        if line.startswith("data:"):
            msg = json.loads(line[5:].strip())
            if "result" in msg or "error" in msg:
                return msg
    raise ToolError("no reply in the event stream")


class Client:
    def __init__(self, url, send=request, name="sleep-cookbook"):
        self.url = url
        self.name = name
        self.session = None
        self._send = send

    def _headers(self):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": PROTOCOL,
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        return headers

    def _post(self, body, timeout):
        try:
            _, headers, text = self._send(
                "POST", self.url, self._headers(), body, timeout
            )
        except (urllib.error.HTTPError, OSError) as e:
            raise ToolError(f"{self.url}: {e}") from None
        if headers.get("mcp-session-id"):
            self.session = headers["mcp-session-id"]
        return message(headers, text)

    def connect(self, timeout=30):
        reply = self._post(
            {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL,
                    "capabilities": {},
                    "clientInfo": {"name": self.name, "version": "1"},
                },
            },
            timeout,
        )
        if reply is None or "error" in reply:
            detail = reply["error"].get("message") if reply else "empty reply"
            raise ToolError(f"initialize {self.url}: {detail}")
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, timeout)

    def call(self, name, arguments=None, timeout=90):
        """Returns the tool's structured result, or its text parsed as JSON."""
        if self.session is None:
            self.connect()
        reply = self._post(
            {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments or {}},
            },
            timeout,
        )
        if reply is None:
            raise ToolError(f"{name}: empty reply")
        if "error" in reply:
            raise ToolError(f"{name}: {reply['error'].get('message')}")
        result = reply["result"]
        text = "".join(
            c.get("text", "")
            for c in result.get("content", [])
            if c.get("type") == "text"
        )
        if result.get("isError"):
            raise ToolError(f"{name}: {text[:300]}")
        if result.get("structuredContent") is not None:
            return result["structuredContent"]
        try:
            return json.loads(text)
        except ValueError:
            raise ToolError(f"{name}: not JSON: {text[:300]}") from None

    def close(self):
        if not self.session:
            return
        try:
            self._send("DELETE", self.url, self._headers(), None, 10)
        except (ToolError, OSError):
            pass
        self.session = None


def read(url, name, arguments):
    client = Client(url)
    try:
        return client.call(name, arguments)
    finally:
        client.close()

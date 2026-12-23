"""连接虚幻编辑器内置 MCP 服务的小客户端(只用标准库,只连本机)。"""
import base64
import json
import time
import urllib.request

URL = "http://127.0.0.1:8000/mcp"


class ToolError(RuntimeError):
    pass


def ref(path):
    return {"refPath": path}


class Unreal:
    def __init__(self, url=URL, timeout=60):
        self.url, self.timeout, self._id = url, timeout, 0
        # 不走系统代理:服务就在本机
        self._http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self._headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        self._rpc("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "harness-demo", "version": "1.0"},
        })
        self._headers["MCP-Protocol-Version"] = "2025-06-18"
        self._rpc("notifications/initialized", notify=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self._http.open(urllib.request.Request(
                self.url, headers=self._headers, method="DELETE"), timeout=5).close()
        except OSError:
            pass

    def _rpc(self, method, params=None, notify=False):
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        if not notify:
            self._id += 1
            body["id"] = self._id
        request = urllib.request.Request(self.url, json.dumps(body).encode(), self._headers)
        with self._http.open(request, timeout=self.timeout) as response:
            session = response.headers.get("Mcp-Session-Id")
            if session:
                self._headers["Mcp-Session-Id"] = session
            raw = response.read().decode("utf-8")
        if notify:
            return None
        if raw.lstrip().startswith("{"):
            return json.loads(raw)
        for line in raw.splitlines():  # SSE 格式的回复
            if line.startswith("data:") and line[5:].strip():
                message = json.loads(line[5:])
                if message.get("id") == body["id"]:
                    return message
        raise ToolError(f"{method}: 没有收到回复")

    def call(self, tool, image_to=None, **arguments):
        """tool 形如 'EditorToolset.LevelToolset.FindActors'。"""
        toolset, name = tool.rsplit(".", 1)
        deadline = time.time() + self.timeout
        while True:
            reply = self._rpc("tools/call", {"name": "call_tool", "arguments": {
                "toolset_name": toolset, "tool_name": name, "arguments": arguments}})
            # 编辑器忙(例如编译着色器)时会声明“未执行、无改动”,可以放心重试
            if "Not run: the Unreal Editor is running a slow task" not in json.dumps(reply):
                break
            if time.time() > deadline:
                raise ToolError(f"{tool}: 编辑器一直忙,已等待 {self.timeout} 秒")
            time.sleep(1)
        if "error" in reply:
            raise ToolError(f"{tool}: {reply['error']}")
        result = reply["result"]
        texts = [c["text"] for c in result["content"] if c["type"] == "text"]
        if result.get("isError"):
            raise ToolError(f"{tool}: {' '.join(texts)}")
        if image_to:
            images = [c for c in result["content"] if c["type"] == "image"]
            if not images:
                raise ToolError(f"{tool}: 没有返回图片")
            image_to.write_bytes(base64.b64decode(images[0]["data"]))
        return json.loads(texts[0]).get("returnValue") if texts else None

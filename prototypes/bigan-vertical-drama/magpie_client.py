import json
import os
import re
import sys
import time
import urllib.request
import urllib.error

MCP_URL = os.environ.get("MCP_IMAGE_URL", "http://127.0.0.1:3425/mcp/magpie/image")


def mcp_call(tool_name: str, arguments: dict, req_id: int = 1) -> dict:
    payload = {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments,
        },
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        MCP_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw = resp.read().decode("utf-8")
    # Handle plain JSON or SSE-wrapped JSON
    raw_stripped = raw.strip()
    if raw_stripped.startswith("data:") or "\ndata:" in raw_stripped:
        for line in raw_stripped.splitlines():
            if line.startswith("data:"):
                candidate = line[len("data:"):].strip()
                if candidate and candidate != "[DONE]":
                    return json.loads(candidate)
    return json.loads(raw_stripped)


def extract_pending_id(resp: dict):
    result = resp.get("result", {})
    meta = result.get("_meta", {})
    pending = meta.get("usemagpie.ai/pending")
    if isinstance(pending, str) and pending:
        return pending
    if isinstance(pending, dict) and pending.get("id"):
        return pending["id"]
    for item in result.get("content", []):
        if item.get("type") == "text":
            txt = item.get("text", "")
            m = re.search(r'id[:\s"`]+([a-zA-Z0-9_\-:.]+)', txt)
            if "generation_result" in txt and m:
                return m.group(1)
    return None


def extract_files(resp: dict) -> list[str]:
    result = resp.get("result", {})
    meta = result.get("_meta", {})
    urls = []
    files = meta.get("usemagpie.ai/files")
    if isinstance(files, list):
        for f in files:
            if isinstance(f, dict) and f.get("url"):
                urls.append(f["url"])
            elif isinstance(f, str):
                urls.append(f)
    for item in result.get("content", []):
        if item.get("type") == "text":
            txt = item.get("text", "")
            for u in re.findall(r'https?://[^\s"\')<>]+', txt):
                if u not in urls:
                    urls.append(u)
            for p in re.findall(r'(/v1/videos/[^\s"\')<>]+|/mcp/magpie/image/files/[^\s"\')<>]+)', txt):
                full = f"http://127.0.0.1:3425{p}"
                if full not in urls:
                    urls.append(full)
    return urls


def extract_inline_image(resp: dict):
    import base64
    result = resp.get("result", {})
    for item in result.get("content", []):
        if item.get("type") == "image" and item.get("data"):
            return base64.b64decode(item["data"]), item.get("mimeType", "image/png")
    return None, None


def download_file(url: str, out_path: str):
    if url.startswith("/"):
        url = f"http://127.0.0.1:3425{url}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = resp.read()
    with open(out_path, "wb") as f:
        f.write(data)
    return len(data)


def run_and_wait(tool_name: str, arguments: dict, out_path: str, max_polls: int = 30):
    print(f"[CALL] {tool_name} -> {out_path}", flush=True)
    resp = mcp_call(tool_name, arguments, req_id=1)
    if "error" in resp:
        raise RuntimeError(f"MCP error: {json.dumps(resp['error'], ensure_ascii=False)}")
    if resp.get("result", {}).get("isError"):
        raise RuntimeError(f"Tool error: {json.dumps(resp['result'], ensure_ascii=False)}")

    poll_count = 0
    while True:
        urls = extract_files(resp)
        raw_img, _ = extract_inline_image(resp)
        if urls:
            size = download_file(urls[0], out_path)
            print(f"[DONE] Downloaded {urls[0]} -> {out_path} ({size} bytes)", flush=True)
            return out_path
        if raw_img and tool_name == "generate_image":
            with open(out_path, "wb") as f:
                f.write(raw_img)
            print(f"[DONE] Saved inline image -> {out_path} ({len(raw_img)} bytes)", flush=True)
            return out_path

        pending_id = extract_pending_id(resp)
        if not pending_id:
            print(f"[WARN] Unexpected response: {json.dumps(resp, ensure_ascii=False)[:1000]}", flush=True)
            raise RuntimeError("No file URL and no pending ID found in response")

        poll_count += 1
        if poll_count > max_polls:
            raise TimeoutError(f"Timed out waiting for {pending_id}")
        print(f"[POLL {poll_count}/{max_polls}] waiting on {pending_id}...", flush=True)
        resp = mcp_call("generation_result", {"id": pending_id}, req_id=poll_count + 1)
        if "error" in resp:
            raise RuntimeError(f"Poll MCP error: {json.dumps(resp['error'], ensure_ascii=False)}")
        if resp.get("result", {}).get("isError"):
            raise RuntimeError(f"Poll tool error: {json.dumps(resp['result'], ensure_ascii=False)}")
        time.sleep(2)


if __name__ == "__main__":
    mode = sys.argv[1]
    out_path = sys.argv[2]
    args_json = sys.argv[3]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    args = json.loads(args_json)
    run_and_wait(mode, args, out_path)

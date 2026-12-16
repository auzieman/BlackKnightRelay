import contextlib
import io
import json
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import arena
import router


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.reply({"data": [{"id": self.server.name}]})

    def reply(self, value):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(value).encode())

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/apply-template":
            return self.reply({"prompt": json.dumps(data)})
        if self.path == "/tokenize":
            return self.reply({"tokens": [0] * len(data["content"])})
        self.server.calls.append(data)
        if data.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write(b'data: {"choices":[]}\n\ndata: [DONE]\n\n')
            return
        self.reply({"choices": [{"message": {"content": "short result"}}]})


class RelayTest(unittest.TestCase):
    def serve(self, handler, name):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        server.calls, server.name = [], name
        threading.Thread(target=server.serve_forever, daemon=True,
                         kwargs={"poll_interval": 0.01}).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        server.url = f"http://127.0.0.1:{server.server_port}"
        return server

    def setUp(self):
        self.a = self.serve(Fake, "first")
        self.b = self.serve(Fake, "second")
        self.relay = self.serve(router.Handler, "relay")
        self.relay.slot = threading.Lock()
        self.relay.output_tokens = 128
        self.relay.routes = {}
        for alias, server, context in [(router.MODEL, self.a, 4096), ("peer", self.b, 1600)]:
            backend = router.Backend(server.url, context, 3)
            self.relay.routes[alias] = backend, router.chunk_graph(backend)

    def call(self, path, body=None):
        data = json.dumps(body).encode() if body else None
        with urlopen(Request(self.relay.url + "/v1" + path, data=data), timeout=5) as r:
            return json.load(r)

    def test_blind(self):
        output = io.StringIO()

        def vote(_):
            self.assertNotIn("peer", output.getvalue())
            return "A"

        with contextlib.redirect_stdout(output):
            winner = arena.compare(self.call, [router.MODEL, "peer"], "review", vote)
        self.assertIn("A = " + winner, output.getvalue())
        for server in [self.a, self.b]:
            self.assertEqual(len(server.calls), 1)
            self.assertEqual(server.calls[0]["model"], server.name)
            self.assertNotIn("tools", server.calls[0])

    def test_unknown(self):
        with self.assertRaises(HTTPError) as error:
            self.call("/chat/completions", {"model": "typo", "messages": []})
        self.assertEqual(error.exception.code, 400)
        self.assertFalse(self.a.calls or self.b.calls)

    def test_default(self):
        self.call("/chat/completions", {"messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(len(self.a.calls), 1)
        self.assertFalse(self.b.calls)

    def test_protected(self):
        messages = [{"role": "system", "content": "keep"},
                    {"role": "developer", "content": "rules"},
                    {"role": "user", "content": "debug"},
                    {"role": "assistant", "tool_calls": [{"id": "t", "type": "function",
                     "function": {"name": "read", "arguments": "{}"}}]},
                    {"role": "tool", "tool_call_id": "t", "content": "z" * 2100}]
        self.call("/chat/completions", {"model": "peer", "messages": messages})
        result = self.b.calls[-1]["messages"]
        self.assertEqual(result[:-1], messages[:-1])
        self.assertEqual(result[-1], dict(messages[-1], content="short result"))
        self.assertGreater(len(self.b.calls), 1)

    def test_overflow(self):
        with self.assertRaises(HTTPError) as error:
            self.call("/chat/completions", {"model": "peer", "messages": [
                {"role": "user", "content": "x" * 1900}]})
        self.assertEqual(error.exception.code, 400)
        self.assertFalse(self.b.calls)

    def test_stream(self):
        body = {"model": "peer", "stream": True,
                "messages": [{"role": "user", "content": "hello"}]}
        req = Request(self.relay.url + "/v1/chat/completions", data=json.dumps(body).encode())
        with urlopen(req, timeout=5) as response:
            self.assertEqual(response.headers.get_content_type(), "text/event-stream")
            self.assertEqual(response.headers["X-Relay-Chunks"], "0")
            self.assertEqual(response.read(), b'data: {"choices":[]}\n\ndata: [DONE]\n\n')
        self.assertFalse(self.a.calls)
        self.assertEqual(len(self.b.calls), 1)

    def test_check_cli(self):
        command = [sys.executable, "arena.py", "--port", str(self.relay.server_port), "--check"]
        result = subprocess.run(command, timeout=10, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("context=4096", result.stdout)
        self.assertIn("context=1600", result.stdout)
        self.assertNotIn("short result", result.stdout)
        self.assertEqual([len(self.a.calls), len(self.b.calls)], [1, 1])
        result = subprocess.run(command + ["missing", "peer"], timeout=10,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown alias", result.stdout)
        self.assertIn("PASS", result.stdout)
        self.assertEqual([len(self.a.calls), len(self.b.calls)], [1, 2])

    def test_compaction_headers(self):
        messages = [{"role": "user", "content": "old " * 500},
                    {"role": "user", "content": "current"}]
        data = json.dumps({"model": "peer", "messages": messages}).encode()
        with urlopen(self.relay.url + "/v1/chat/completions", data, timeout=5) as r:
            h = r.headers
            self.assertGreater(int(h["X-Relay-Original"]), int(h["X-Relay-Budget"]))
            self.assertLessEqual(int(h["X-Relay-Final"]), int(h["X-Relay-Budget"]))
            self.assertGreater(int(h["X-Relay-Chunks"]), 0)
            self.assertEqual(h["X-Relay-DroppedTools"], "0")
        self.assertEqual(self.b.calls[-1]["messages"][-1], messages[-1])

    def test_unavailable_route_does_not_stop_checks(self):
        self.a.shutdown()
        self.a.server_close()
        result = subprocess.run([sys.executable, "arena.py", "--port",
                                 str(self.relay.server_port), "--check", router.MODEL, "peer"],
                                timeout=10, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("HTTP 502", result.stdout)
        self.assertIn("PASS 'peer'", result.stdout)

    def test_directive_routes_without_leaking_metadata(self):
        self.relay.directives = True
        body = {
            "messages": [
                {"role": "system", "content": "Keep my rules."},
                {"role": "user", "content": "::route=peer mode=triage\nCheck this log."},
            ],
            "tools": [{"type": "function", "function": {"name": "run"}}],
            "tool_choice": "auto",
            "functions": [{"name": "legacy"}],
            "function_call": "auto",
        }
        self.call("/chat/completions", body)
        self.assertFalse(self.a.calls)
        [request] = self.b.calls
        self.assertEqual(request["messages"][1], body["messages"][0])
        self.assertEqual(request["messages"][2]["content"], "Check this log.")
        self.assertEqual(request["messages"][0]["content"], router.TRIAGE_INSTRUCTION)
        self.assertNotIn("tools", request)
        self.assertNotIn("tool_choice", request)
        self.assertNotIn("functions", request)
        self.assertNotIn("function_call", request)

    def test_directive_ignores_embedded_tags_and_requires_opt_in(self):
        tagged = "::route=peer\nKeep this literal."
        self.call("/chat/completions", {"messages": [{"role": "user", "content": tagged}]})
        self.relay.directives = True
        messages = [{"role": "user", "content": tagged},
                    {"role": "assistant", "content": "Understood."},
                    {"role": "user", "content": "Read this log:\n::route=peer"}]
        self.call("/chat/completions", {"messages": messages})
        self.assertFalse(self.b.calls)
        self.assertEqual(self.a.calls[0]["messages"][0]["content"], tagged)
        self.assertEqual(self.a.calls[1]["messages"], messages)

    def test_directive_rejects_unknown_route_or_mode(self):
        self.relay.directives = True
        for line in ("::route=missing", "::mode=publish", "::resume=job-1"):
            with self.subTest(line=line), self.assertRaises(HTTPError) as error:
                self.call("/chat/completions", {"messages": [
                    {"role": "user", "content": line + "\nInspect the failure."}]})
            with error.exception:
                self.assertEqual(error.exception.code, 400)
        self.assertFalse(self.a.calls or self.b.calls)

"""A responsive local web interface for Ultron."""

import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import anthropic
import requests
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
MODEL = os.getenv("ULTRON_MODEL", "claude-3-5-haiku-latest")


def build_system_prompt(profile):
    prompt = (
        "You are Ultron, a warm, direct, and highly capable personal AI assistant. "
        "Be concise, practical, and honest about uncertainty. "
        "Keep answers easy to read aloud and use formatting only when it improves clarity."
    )
    name = str(profile.get("name", "")).strip()[:80]
    context = str(profile.get("context", "")).strip()[:1200]
    if name:
        prompt += f" The user's name is {name}. Address them naturally."
    if context:
        prompt += f" The user shared this personal context: {context}"
    return prompt


def chat(history, profile):
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is not configured.")

    clean_history = []
    for message in history[-24:]:
        role = message.get("role")
        content = str(message.get("content", "")).strip()
        if role in {"user", "assistant"} and content:
            clean_history.append({"role": role, "content": content[:6000]})
    if not clean_history:
        raise ValueError("Enter a message.")

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=build_system_prompt(profile),
        messages=clean_history,
    )
    return "".join(block.text for block in response.content if block.type == "text")


class UltronHandler(BaseHTTPRequestHandler):
    server_version = "UltronWeb/1.0"

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_static_or_status(self, include_body=True):
        path = urlparse(self.path).path
        if path == "/api/status":
            key_configured = bool(os.getenv("ANTHROPIC_API_KEY"))
            voice_configured = bool(
                os.getenv("ELEVENLABS_API_KEY") and os.getenv("ELEVENLABS_VOICE_ID")
            )
            self.send_json(
                200,
                {
                    "ready": key_configured,
                    "voice": voice_configured,
                    "model": MODEL,
                },
            )
            return

        if path in {"", "/"}:
            path = "/index.html"
        target = (STATIC_DIR / path.lstrip("/")).resolve()
        if not target.is_relative_to(STATIC_DIR.resolve()):
            self.send_json(404, {"error": "Not found"})
            return
        if not target.is_file():
            self.send_json(404, {"error": "Not found"})
            return

        content = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        if include_body:
            self.wfile.write(content)

    def do_HEAD(self):
        self.send_static_or_status(include_body=False)

    def do_GET(self):
        self.send_static_or_status(include_body=True)

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/chat":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length))
                answer = chat(data.get("history", []), data.get("profile", {}))
                self.send_json(200, {"answer": answer})
            except (json.JSONDecodeError, ValueError, RuntimeError) as error:
                self.send_json(400, {"error": str(error)})
            except Exception as error:
                print(f"Ultron chat error: {error}", file=sys.stderr)
                self.send_json(500, {"error": "Ultron could not answer. Try again."})
            return

        if path == "/api/voice":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length))
                key = os.getenv("ELEVENLABS_API_KEY")
                voice_id = os.getenv("ELEVENLABS_VOICE_ID")
                text = str(data.get("text", "")).strip()[:4000]
                if not (key and voice_id):
                    self.send_json(400, {"error": "ElevenLabs is not configured."})
                    return
                if not text:
                    self.send_json(400, {"error": "Enter text to speak."})
                    return
                response = requests.post(
                    f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                    headers={"xi-api-key": key},
                    json={"text": text, "model_id": "eleven_multilingual_v2"},
                    timeout=60,
                )
                response.raise_for_status()
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(response.content)))
                self.end_headers()
                self.wfile.write(response.content)
            except requests.RequestException as error:
                print(f"Ultron voice error: {error}", file=sys.stderr)
                self.send_json(502, {"error": "Voice service is unavailable."})
            except (json.JSONDecodeError, ValueError) as error:
                self.send_json(400, {"error": str(error)})
            return

        self.send_json(404, {"error": "Not found"})

    def log_message(self, message_format, *args):
        print(f"{self.address_string()} - {message_format % args}")


def main():
    host = os.getenv("ULTRON_HOST", "127.0.0.1")
    port = int(os.getenv("ULTRON_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), UltronHandler)
    print(f"Ultron web interface: http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

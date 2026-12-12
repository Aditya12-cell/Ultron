"""Ultron: a small AI assistant that takes prompts and can speak its replies."""
import os
import subprocess
import sys
import tempfile

import anthropic
import requests
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = (
    "You are Ultron, a helpful personal AI assistant. "
    "You are calm, sharp and confident. Keep answers short and clear, "
    "because they may be read aloud. Say so when you are not sure."
)
MODEL = os.getenv("ULTRON_MODEL", "claude-haiku-5-5")


def think(client, history):
    reply = client.messages.create(
        model=MODEL, max_tokens=1024, system=SYSTEM_PROMPT, messages=history
    )
    return "".join(b.text for b in reply.content if b.type == "text")


def play(path):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        opener = "afplay" if sys.platform == "darwin" else "xdg-open"
        subprocess.run([opener, path], check=False)


def speak(text):
    key, voice = os.getenv("ELEVENLABS_API_KEY"), os.getenv("ELEVENLABS_VOICE_ID")
    if not (key and voice):
        return  # voice is optional
    response = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
        headers={"xi-api-key": key},
        json={"text": text, "model_id": "eleven_multilingual_v2"},
        timeout=60,
    )
    response.raise_for_status()
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as audio:
        audio.write(response.content)
    play(audio.name)


def main():
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Add ANTHROPIC_API_KEY to your .env file first.")
    client = anthropic.Anthropic()
    history = []
    print("Ultron online. Type 'exit' to quit.")
    while True:
        try:
            prompt = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if prompt.lower() in {"exit", "quit"}:
            break
        if not prompt:
            continue
        history.append({"role": "user", "content": prompt})
        try:
            answer = think(client, history)
        except anthropic.APIError as error:
            history.pop()
            print(f"Ultron could not answer: {error}")
            continue
        history.append({"role": "assistant", "content": answer})
        print(f"\nUltron: {answer}")
        try:
            speak(answer)
        except (requests.RequestException, OSError) as error:
            print(f"(Voice failed: {error})")
    print("\nUltron offline.")


if __name__ == "__main__":
    main()

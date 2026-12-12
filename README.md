# Ultron

Ultron is a personal AI assistant with a responsive web interface and an optional terminal interface.

## Run the web assistant

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file:

   ```env
   ANTHROPIC_API_KEY=your_key
   ULTRON_MODEL=claude-3-5-haiku-latest

   # Optional ElevenLabs voice output
   ELEVENLABS_API_KEY=your_key
   ELEVENLABS_VOICE_ID=your_voice_id
   ```

3. Start Ultron:

   ```bash
   python app.py
   ```

Open `http://127.0.0.1:8080`. Set your name and personal context from the profile panel.

Voice input uses the browser's Web Speech API. To use ElevenLabs voice output, integrate `/api/voice` or add browser playback from a future control.

The terminal interface remains available with:

```bash
python ultron.py
```
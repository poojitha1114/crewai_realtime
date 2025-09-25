# Mock Servers for CrewAI Hebrew Support

This directory contains minimal mock servers to prevent "Cannot connect" errors in the NikudAgent and TTSAgent.

## Overview

The CrewAI Hebrew support simulation uses two agents that connect to external services:

- **NikudAgent** (`agents/nikud_agent.py`) - Connects to Phonikud service on port 8000
- **TTSAgent** (`agents/tts_agent.py`) - Connects to Chatterbox TTS service on port 8001

Since the actual Phonikud and Chatterbox server code is not included in this repository, these mock servers provide the necessary API endpoints to prevent connection errors.

## Mock Servers

### 1. Phonikud Server (`phonikud_server.py`)

**Port:** 8000  
**Purpose:** Hebrew nikud (diacritics) processing

**Endpoints:**
- `GET /health` - Health check
- `GET /info` - Service information
- `POST /add_nikud` - Add nikud to Hebrew text
- `POST /batch_add_nikud` - Batch nikud processing
- `POST /process` - Generic processing endpoint

**Example Request:**
```bash
curl -X POST http://localhost:8000/add_nikud \
  -H "Content-Type: application/json" \
  -d '{"text": "שלום עולם", "options": {}}'
```

### 2. Chatterbox TTS Server (`chatterbox_server.py`)

**Port:** 8001  
**Purpose:** Hebrew text-to-speech synthesis

**Endpoints:**
- `GET /health` - Health check
- `GET /info` - Service information
- `GET /voices` - Available Hebrew voices
- `POST /synthesize` - Synthesize speech (returns WAV audio)
- `POST /tts` - Simple TTS endpoint (returns audio URL)
- `GET /fake_audio.wav` - Serves fake audio file

**Example Request:**
```bash
curl -X POST http://localhost:8001/tts \
  -H "Content-Type: application/json" \
  -d '{"text": "שלום עולם"}'
```

## Installation & Setup

### Prerequisites

Make sure you have the required dependencies installed:

```bash
pip install fastapi uvicorn
```

### Starting the Servers

#### Option 1: Use the startup scripts (Recommended)

**Windows:**
```cmd
run_servers.bat
```

**Linux/Mac:**
```bash
chmod +x run_servers.sh
./run_servers.sh
```

#### Option 2: Start servers manually

**Terminal 1 - Phonikud Server:**
```bash
cd servers
uvicorn phonikud_server:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Chatterbox TTS Server:**
```bash
cd servers
uvicorn chatterbox_server:app --host 0.0.0.0 --port 8001 --reload
```

### Testing the Setup

Run the test script to verify everything works:

```bash
python test_mock_servers.py
```

This will test both servers and their integration with the existing agents.

## Server Features

### Phonikud Server Features

- **Mock Nikud Processing:** Adds realistic Hebrew diacritics to text
- **Batch Processing:** Supports processing multiple texts at once
- **Error Handling:** Proper HTTP status codes and error messages
- **Logging:** Detailed logging for debugging

### Chatterbox TTS Server Features

- **Mock Audio Generation:** Creates realistic WAV files with silence
- **Hebrew Voice Support:** Supports male and female Hebrew voices
- **Duration Estimation:** Calculates realistic audio duration based on text length
- **Multiple Endpoints:** Supports both `/synthesize` and `/tts` endpoints
- **Audio Serving:** Serves fake audio files via HTTP

## API Documentation

Once the servers are running, you can view the interactive API documentation:

- **Phonikud API Docs:** http://localhost:8000/docs
- **Chatterbox API Docs:** http://localhost:8001/docs

## Troubleshooting

### Port Already in Use

If you get "port already in use" errors:

1. Check what's using the ports:
   ```bash
   netstat -an | findstr ":8000"
   netstat -an | findstr ":8001"
   ```

2. Kill the processes or use different ports by modifying the server files.

### Import Errors

If you get import errors when running the test script:

1. Make sure you're in the project root directory
2. Check that the `agents/` directory exists and contains the agent files
3. Install missing dependencies: `pip install requests pydantic`

### Connection Refused

If the agents still can't connect:

1. Verify the servers are running: check http://localhost:8000/health and http://localhost:8001/health
2. Check firewall settings
3. Try using `127.0.0.1` instead of `localhost`

## Development

### Modifying the Mock Responses

You can customize the mock responses by editing the server files:

- **Phonikud responses:** Modify `_add_mock_nikud()` function in `phonikud_server.py`
- **TTS responses:** Modify `_create_mock_audio()` function in `chatterbox_server.py`

### Adding New Endpoints

To add new endpoints, simply add new FastAPI route handlers to the respective server files.

### Logging

Both servers use Python's logging module. You can adjust the log level by modifying the `logging.basicConfig(level=logging.INFO)` line in each server file.

## Production Notes

⚠️ **Important:** These are mock servers for development/testing only. They:

- Generate fake/silent audio files
- Don't perform real Hebrew nikud processing
- Are not optimized for production use
- Don't include authentication or rate limiting

For production use, you would need to integrate with real Phonikud and Chatterbox services or implement proper Hebrew processing and TTS functionality.

# Hate Speech Filter Server for Obot

This is a FastAPI-based webhook server for [Obot](https://github.com/obot-platform/obot) that provides Toxic content and Hate Speech filtering capabilities.

It functions similarly to the `pii-demo-filter-server` but uses `alt-profanity-check` (a fast, lightweight ML approach based on a linear SVM model) to detect profanity/toxicity before Obot processes or returns the request.

## Running the Server

### Using Python locally
Create a virtual environment and use pip or `uv` to install the dependencies in `pyproject.toml`, then execute:

```bash
uv venv
source .venv/bin/activate
uv pip install -e .
export WEBHOOK_SECRET="your_secret_here"
export HOST="0.0.0.0"
export PORT="8000"
python main.py
```

### Using Docker
You can easily build and run with Docker:

```bash
docker build -t hate-speech-filter-server .
docker run -p 8000:8000 -e WEBHOOK_SECRET=your_secret_here hate-speech-filter-server
```

## Configuring Obot
1. Ensure this server is running and accessible (via localhost, Docker networking, or Ngrok).
2. Set the webhook URL (e.g., `http://localhost:8000/webhook/filter`) and the matching `WEBHOOK_SECRET` in your Obot API/Gateway configuration.
3. Obot will automatically intercept JSON-RPC messages and forward them here. If the message parameters or results contain toxic text above the confidence threshold, it will return a `400 Bad Request` and halt processing.

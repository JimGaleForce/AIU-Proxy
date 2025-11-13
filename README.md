# AIU CORS Proxy Server

A secure, lightweight proxy server to bypass CORS (Cross-Origin Resource Sharing) restrictions for AI provider APIs that don't support direct browser access.

## 🎯 Purpose

Some AI provider APIs (like Google Gemini, Anthropic Claude, Moonshot AI) don't enable CORS headers, preventing direct API calls from browsers. This proxy server:

- ✅ Forwards requests to CORS-blocked APIs
- ✅ Returns responses with proper CORS headers
- ✅ Supports streaming for real-time AI responses
- ✅ Secured with domain whitelist (only proxies to approved AI providers)
- ✅ Simple to download, install, and run locally

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Download the proxy files** (or clone the AIU repository):
   ```bash
   # If you have the AIU repo
   cd AIU/cors-proxy

   # Or download just the proxy folder
   # Download: proxy.py, requirements.txt, README.md
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the proxy server**:
   ```bash
   python proxy.py
   ```

   The proxy will start on `http://localhost:8765` by default.

### Verify It's Running

Open your browser and go to:
```
http://localhost:8765/health
```

You should see:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "allowed_domains": [...]
}
```

## ⚙️ Configuration

### Command-Line Options

```bash
# Run on a different port
python proxy.py --port 9000

# Run on all network interfaces (allows access from other devices)
python proxy.py --host 0.0.0.0

# Enable debug logging
python proxy.py --debug

# Combine options
python proxy.py --host 0.0.0.0 --port 9000 --debug
```

### Environment Variables

```bash
# Linux/Mac
export PROXY_PORT=9000
export PROXY_HOST=localhost
export PROXY_DEBUG=true

# Windows (CMD)
set PROXY_PORT=9000
set PROXY_HOST=localhost
set PROXY_DEBUG=true

# Windows (PowerShell)
$env:PROXY_PORT=9000
$env:PROXY_HOST="localhost"
$env:PROXY_DEBUG="true"
```

## 🔧 Using with AIU Chat Platform

### Step 1: Start the Proxy

```bash
cd cors-proxy
python proxy.py
```

Keep this terminal window open while using AIU.

### Step 2: Configure AIU to Use the Proxy

1. Open AIU Chat Platform: `http://localhost:5173` (or your deployment URL)
2. Click the **Settings** button (⚙️) in the top-right corner
3. Navigate to the **Global Settings** tab
4. Enable **"Use CORS Proxy"**
5. Enter the proxy URL: `http://localhost:8765`
6. Click **Save**

### Step 3: Use CORS-Blocked Providers

Now you can use providers that were previously blocked by CORS:

- ✅ **Google Gemini** - Direct API access
- ✅ **Moonshot AI (Kimi)** - Chinese AI models
- ✅ **Anthropic Claude** - Direct API (if you prefer over OpenRouter)
- ✅ **Azure OpenAI** - Custom deployments

The proxy automatically routes requests when these providers are selected.

## 🔒 Security Features

### Domain Whitelist

The proxy **only forwards requests to whitelisted domains**. This prevents abuse and ensures the proxy can't be used as an open proxy for any website.

**Whitelisted Domains:**
- `generativelanguage.googleapis.com` (Google Gemini)
- `ai.google.dev` (Google AI)
- `api.anthropic.com` (Anthropic Claude)
- `api.moonshot.cn` (Moonshot AI)
- `platform.moonshot.ai` (Moonshot AI)
- `api.perplexity.ai` (Perplexity AI)
- `*.openai.azure.com` (Azure OpenAI - wildcard for custom deployments)
- `api.together.ai` (Together AI)
- `api.cohere.ai` (Cohere AI)
- `api.ai21.com` (AI21 Labs)

### Header Sanitization

The proxy removes sensitive headers that could cause security issues:
- `host`, `connection`, `accept-encoding`, `content-length`

These are either recalculated or handled by the proxy itself.

### API Key Protection

In production mode (non-debug), API keys and tokens are **never logged**. Sensitive headers are redacted from logs.

## 📡 API Reference

### POST /proxy

Main proxy endpoint for forwarding requests.

**Request Body (JSON):**
```json
{
  "url": "https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:streamGenerateContent?key=YOUR_KEY",
  "method": "POST",
  "headers": {
    "Content-Type": "application/json"
  },
  "body": "{\"contents\": [{\"role\": \"user\", \"parts\": [{\"text\": \"Hello\"}]}]}"
}
```

**Response:**
- Streams the response from the target API
- Includes CORS headers for browser access
- Preserves `Transfer-Encoding: chunked` for streaming responses

**Error Responses:**

| Status Code | Description |
|-------------|-------------|
| 400 | Invalid request (missing `url` field) |
| 403 | Domain not whitelisted |
| 502 | Proxy request failed (target API error) |
| 504 | Request timeout (300s) |
| 500 | Internal server error |

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "allowed_domains": ["generativelanguage.googleapis.com", ...]
}
```

## 🚀 Production Deployment

### Option 1: Run with Gunicorn (Linux/Mac)

```bash
gunicorn -w 4 -b 0.0.0.0:8765 proxy:app
```

- `-w 4`: Run 4 worker processes
- `-b 0.0.0.0:8765`: Bind to all interfaces on port 8765

### Option 2: Run with Waitress (Windows)

```bash
waitress-serve --host=0.0.0.0 --port=8765 proxy:app
```

### Option 3: Run as a Service (Linux)

Create a systemd service file:

```ini
# /etc/systemd/system/aiu-cors-proxy.service
[Unit]
Description=AIU CORS Proxy Server
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/AIU/cors-proxy
Environment="PROXY_PORT=8765"
Environment="PROXY_HOST=0.0.0.0"
ExecStart=/usr/bin/python3 /path/to/AIU/cors-proxy/proxy.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl enable aiu-cors-proxy
sudo systemctl start aiu-cors-proxy
sudo systemctl status aiu-cors-proxy
```

### Option 4: Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY proxy.py .

EXPOSE 8765

ENV PROXY_HOST=0.0.0.0
ENV PROXY_PORT=8765

CMD ["python", "proxy.py"]
```

Build and run:
```bash
docker build -t aiu-cors-proxy .
docker run -d -p 8765:8765 --name aiu-proxy aiu-cors-proxy
```

## 🧪 Testing

### Test with cURL

```bash
# Health check
curl http://localhost:8765/health

# Test proxy (example with Gemini)
curl -X POST http://localhost:8765/proxy \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://generativelanguage.googleapis.com/v1/models?key=YOUR_API_KEY",
    "method": "GET",
    "headers": {
      "Content-Type": "application/json"
    }
  }'
```

### Test Streaming

```bash
# Test with streaming response (Gemini chat)
curl -X POST http://localhost:8765/proxy \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:streamGenerateContent?key=YOUR_KEY",
    "method": "POST",
    "headers": {
      "Content-Type": "application/json"
    },
    "body": "{\"contents\": [{\"role\": \"user\", \"parts\": [{\"text\": \"Hello, how are you?\"}]}]}"
  }'
```

## 🐛 Troubleshooting

### Proxy won't start

**Error: `Address already in use`**
- Another process is using port 8765
- Solution: Use a different port with `--port 9000`

**Error: `ModuleNotFoundError: No module named 'flask'`**
- Dependencies not installed
- Solution: Run `pip install -r requirements.txt`

### AIU can't connect to proxy

**Error: `Failed to connect to proxy`**
- Proxy is not running
- Solution: Start the proxy with `python proxy.py`

**Error: `CORS error when using proxy`**
- Proxy URL is incorrect in AIU settings
- Solution: Verify it's `http://localhost:8765` (no trailing slash)

### Domain blocked

**Error: `Domain not allowed`**
- The target API is not in the whitelist
- Solution: Add the domain to `ALLOWED_DOMAINS` in `proxy.py`
- Edit line ~35-51 and add your domain

### Slow responses

- Check your internet connection
- Try running with `--debug` to see what's happening
- Verify the target API is responding (test with cURL directly)

## 📝 Logs

### View Logs

The proxy logs all requests to stdout:

```
2025-11-13 10:30:15 - INFO - Proxying POST request to https://generativelanguage.googleapis.com/v1/...
2025-11-13 10:30:16 - INFO - Response: 200 OK
```

### Debug Logging

Enable detailed logging:
```bash
python proxy.py --debug
```

Debug logs include:
- Request headers (sanitized)
- Response headers
- Stream chunk information
- Detailed error traces

## 🛡️ Security Best Practices

### Local Development
- ✅ Run on `localhost` (default)
- ✅ Only you can access the proxy

### Production Deployment
- ✅ Use HTTPS (put behind nginx/Caddy with TLS)
- ✅ Add authentication (API key header check)
- ✅ Rate limiting (use nginx `limit_req_zone`)
- ✅ Firewall rules (restrict to known IPs)
- ⚠️ **Never expose proxy publicly without authentication**

### Adding Authentication (Optional)

Edit `proxy.py` and add before `@app.route('/proxy')`:

```python
PROXY_AUTH_KEY = os.getenv('PROXY_AUTH_KEY', 'your-secret-key')

@app.before_request
def check_auth():
    if request.path == '/health':
        return  # Allow health checks

    auth_key = request.headers.get('X-Proxy-Auth')
    if auth_key != PROXY_AUTH_KEY:
        return jsonify({'error': 'Unauthorized'}), 401
```

Then update AIU frontend to send the header.

## 📦 Files

```
cors-proxy/
├── proxy.py           # Main proxy server
├── requirements.txt   # Python dependencies
└── README.md         # This file
```

## 🆘 Support

- **Documentation**: See `docs/cors-proxy-architecture.md` for technical details
- **Issues**: Report bugs in the AIU repository
- **Questions**: Check the AIU documentation or open an issue

## 📄 License

Part of the AIU (AI University) project. Same license as the main project.

## 🎓 How It Works

1. **AIU Frontend** detects a CORS-blocked provider is being used
2. **AIU Frontend** sends a request to the proxy with the target URL and payload
3. **Proxy Server** validates the domain is whitelisted
4. **Proxy Server** forwards the request to the AI provider API
5. **AI Provider** sends the response (possibly streaming)
6. **Proxy Server** streams the response back to AIU with CORS headers
7. **AIU Frontend** receives and displays the response

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│             │         │              │         │             │
│  Browser    │────────>│  CORS Proxy  │────────>│  AI API     │
│  (AIU)      │         │  (localhost) │         │  (Gemini)   │
│             │<────────│              │<────────│             │
└─────────────┘         └──────────────┘         └─────────────┘
   CORS OK!              No CORS!                 CORS Blocked
```

## ✨ Features Summary

| Feature | Status |
|---------|--------|
| Domain whitelist | ✅ |
| Streaming support | ✅ |
| CORS headers | ✅ |
| Health check endpoint | ✅ |
| Request logging | ✅ |
| Debug mode | ✅ |
| API key redaction | ✅ |
| Error handling | ✅ |
| Configurable port/host | ✅ |
| Production WSGI servers | ✅ |
| Docker support | ✅ |
| Authentication | ⚠️ Optional (see docs) |
| Rate limiting | ⚠️ Optional (use nginx) |

---

**Made for AIU Chat Platform** - Enabling access to all AI providers, CORS or not! 🚀

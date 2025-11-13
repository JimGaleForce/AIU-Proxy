/**
 * Simple CORS Proxy Server for AIU
 *
 * This proxy server allows the frontend to make requests to CORS-blocked APIs
 * like Moonshot AI, Google Gemini, and Replicate.
 *
 * Usage:
 *   npm install express cors
 *   node server.js
 *
 * The proxy will run on http://localhost:8765
 */

const express = require('express');
const cors = require('cors');

const app = express();
const PORT = 8765;

// Enable CORS for all origins (adjust for production)
app.use(cors());
app.use(express.json({ limit: '50mb' }));

/**
 * Health check endpoint
 */
app.get('/health', (req, res) => {
  res.json({ status: 'ok', message: 'CORS Proxy is running' });
});

/**
 * Main proxy endpoint
 *
 * Request body format:
 * {
 *   url: string,        // Target API URL
 *   method: string,     // HTTP method (GET, POST, etc.)
 *   headers: object,    // Request headers
 *   body?: string       // Request body (for POST/PUT/PATCH)
 * }
 */
app.post('/proxy', async (req, res) => {
  try {
    const { url, method = 'GET', headers = {}, body } = req.body;

    if (!url) {
      return res.status(400).json({ error: 'URL is required' });
    }

    console.log(`[Proxy] ${method} ${url}`);

    // Make the proxied request
    const fetchOptions = {
      method,
      headers: {
        ...headers,
        // Remove host header to avoid conflicts
        host: undefined
      }
    };

    if (body && ['POST', 'PUT', 'PATCH'].includes(method.toUpperCase())) {
      fetchOptions.body = body;
    }

    const response = await fetch(url, fetchOptions);

    // Forward response headers
    const responseHeaders = {};
    response.headers.forEach((value, key) => {
      // Skip headers that might cause issues
      if (!['transfer-encoding', 'connection', 'keep-alive'].includes(key.toLowerCase())) {
        responseHeaders[key] = value;
      }
    });

    // Set response headers
    Object.entries(responseHeaders).forEach(([key, value]) => {
      res.setHeader(key, value);
    });

    // Set status code
    res.status(response.status);

    // Stream the response body
    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const text = decoder.decode(value, { stream: true });
      res.write(text);
    }

    res.end();

  } catch (error) {
    console.error('[Proxy] Error:', error);
    res.status(500).json({
      error: 'Proxy request failed',
      message: error.message
    });
  }
});

// Start the server
app.listen(PORT, () => {
  console.log(`🚀 CORS Proxy Server running on http://localhost:${PORT}`);
  console.log(`   Health check: http://localhost:${PORT}/health`);
  console.log(`   Proxy endpoint: http://localhost:${PORT}/proxy`);
});

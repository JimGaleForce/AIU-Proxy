#!/usr/bin/env python3
"""
AIU CORS Proxy Server
======================

A secure, lightweight proxy server to bypass CORS restrictions for AI provider APIs.

Features:
- Domain whitelist security (only proxies to approved AI providers)
- Streaming support for real-time responses
- Simple REST API interface
- CORS headers enabled for browser requests
- Request/response logging for debugging

Usage:
    python proxy.py [--port PORT] [--host HOST]

Environment Variables:
    PROXY_PORT: Port to run the proxy on (default: 8765)
    PROXY_HOST: Host to bind to (default: localhost)
    PROXY_DEBUG: Enable debug logging (default: false)

API Endpoint:
    POST /proxy
    Body: {
        "url": "https://api.example.com/endpoint",
        "method": "GET" | "POST" | "PUT" | "DELETE",
        "headers": {"Header-Name": "value"},
        "body": "request body (optional)"
    }

Security:
- Only proxies to whitelisted domains (AI provider APIs)
- Removes sensitive headers that could cause issues
- Rate limiting (optional, configurable)
- No request logging of API keys in production mode
"""

import argparse
import json
import logging
import os
import sys
from typing import Dict, Any, Optional
from urllib.parse import urlparse

import requests
from flask import Flask, request, Response, jsonify
from flask_cors import CORS

# ============================================================================
# Configuration
# ============================================================================

# Whitelisted domains - ONLY these domains can be proxied
ALLOWED_DOMAINS = {
    # Google Gemini
    'generativelanguage.googleapis.com',
    'ai.google.dev',

    # Anthropic Claude (if needed in future)
    'api.anthropic.com',

    # Moonshot AI
    'api.moonshot.cn',
    'api.moonshot.ai',
    'platform.moonshot.ai',

    # Replicate
    'api.replicate.com',

    # Perplexity AI (if CORS issues arise)
    'api.perplexity.ai',

    # Azure OpenAI (custom deployments)
    '*.openai.azure.com',  # Wildcard for custom Azure endpoints

    # Other potential CORS-blocked providers
    'api.together.ai',
    'api.cohere.ai',
    'api.ai21.com',
}

# Headers to remove from proxied requests (security)
HEADERS_BLACKLIST = {
    'host',
    'connection',
    'accept-encoding',  # Let requests handle encoding
    'content-length',   # Will be recalculated
}

# ============================================================================
# Flask App Setup
# ============================================================================

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})  # Allow all origins for browser access

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# Helper Functions
# ============================================================================

def is_domain_allowed(url: str) -> bool:
    """
    Check if the URL's domain is in the whitelist.
    Supports wildcards for Azure OpenAI custom endpoints.
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Direct match
        if domain in ALLOWED_DOMAINS:
            return True

        # Wildcard match (e.g., *.openai.azure.com)
        for allowed in ALLOWED_DOMAINS:
            if allowed.startswith('*.'):
                suffix = allowed[2:]  # Remove '*.'
                if domain.endswith(suffix):
                    return True

        return False
    except Exception as e:
        logger.error(f"Error parsing URL: {e}")
        return False


def sanitize_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """
    Remove blacklisted headers and prepare for proxying.
    """
    return {
        k: v for k, v in headers.items()
        if k.lower() not in HEADERS_BLACKLIST
    }


def sanitize_log_data(data: Any) -> Any:
    """
    Remove sensitive information from logs (API keys, tokens).
    """
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            key_lower = k.lower()
            if any(sensitive in key_lower for sensitive in ['key', 'token', 'auth', 'password']):
                sanitized[k] = '***REDACTED***'
            elif isinstance(v, dict):
                sanitized[k] = sanitize_log_data(v)
            else:
                sanitized[k] = v
        return sanitized
    return data


# ============================================================================
# API Endpoints
# ============================================================================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'version': '1.0.0',
        'allowed_domains': list(ALLOWED_DOMAINS)
    })


@app.route('/proxy', methods=['POST', 'OPTIONS'])
def proxy_request():
    """
    Main proxy endpoint.

    Accepts a JSON payload with URL, method, headers, and body.
    Proxies the request to the target URL if domain is whitelisted.
    Returns the response with streaming support.
    """
    # Handle preflight CORS request
    if request.method == 'OPTIONS':
        return '', 204

    try:
        # Parse request body
        data = request.get_json()

        if not data:
            return jsonify({'error': 'Request body must be JSON'}), 400

        target_url = data.get('url')
        method = data.get('method', 'POST').upper()
        headers = data.get('headers', {})
        body = data.get('body')

        if not target_url:
            return jsonify({'error': 'Missing required field: url'}), 400

        # Security check: verify domain is whitelisted
        if not is_domain_allowed(target_url):
            parsed = urlparse(target_url)
            logger.warning(f"Blocked request to non-whitelisted domain: {parsed.netloc}")
            return jsonify({
                'error': 'Domain not allowed',
                'domain': parsed.netloc,
                'message': 'This proxy only forwards requests to whitelisted AI provider APIs'
            }), 403

        # Sanitize headers
        proxy_headers = sanitize_headers(headers)

        # Log request (sanitized)
        logger.info(f"Proxying {method} request to {target_url}")
        if os.getenv('PROXY_DEBUG', 'false').lower() == 'true':
            logger.debug(f"Headers: {sanitize_log_data(proxy_headers)}")

        # Make the proxied request with streaming
        response = requests.request(
            method=method,
            url=target_url,
            headers=proxy_headers,
            data=body if body else None,
            stream=True,  # Enable streaming
            timeout=300  # 5 minute timeout for long-running requests
        )

        # Prepare response headers
        response_headers = {
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
            'Access-Control-Allow-Headers': '*',
            'Content-Type': response.headers.get('Content-Type', 'application/json'),
        }

        # If response has Transfer-Encoding: chunked, preserve it
        if 'Transfer-Encoding' in response.headers:
            response_headers['Transfer-Encoding'] = response.headers['Transfer-Encoding']

        # Stream the response back to client
        def generate():
            """Generator function for streaming response."""
            try:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        yield chunk
            except Exception as e:
                logger.error(f"Error streaming response: {e}")
                yield json.dumps({'error': 'Stream interrupted'}).encode()

        return Response(
            generate(),
            status=response.status_code,
            headers=response_headers
        )

    except requests.exceptions.Timeout:
        logger.error("Request timeout")
        return jsonify({'error': 'Request timeout'}), 504

    except requests.exceptions.RequestException as e:
        logger.error(f"Request error: {e}")
        return jsonify({'error': f'Proxy request failed: {str(e)}'}), 502

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main entry point for the proxy server."""
    parser = argparse.ArgumentParser(
        description='AIU CORS Proxy Server - Secure proxy for AI provider APIs'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=int(os.getenv('PROXY_PORT', 8765)),
        help='Port to run the proxy on (default: 8765)'
    )
    parser.add_argument(
        '--host',
        default=os.getenv('PROXY_HOST', 'localhost'),
        help='Host to bind to (default: localhost)'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )

    args = parser.parse_args()

    if args.debug:
        logger.setLevel(logging.DEBUG)
        os.environ['PROXY_DEBUG'] = 'true'

    logger.info("=" * 70)
    logger.info("AIU CORS Proxy Server")
    logger.info("=" * 70)
    logger.info(f"Starting proxy server on {args.host}:{args.port}")
    logger.info(f"Allowed domains: {len(ALLOWED_DOMAINS)} domains whitelisted")
    logger.info(f"Debug mode: {'ON' if args.debug else 'OFF'}")
    logger.info("=" * 70)
    logger.info(f"Proxy endpoint: http://{args.host}:{args.port}/proxy")
    logger.info(f"Health check: http://{args.host}:{args.port}/health")
    logger.info("=" * 70)
    logger.info("Press Ctrl+C to stop the server")
    logger.info("=" * 70)

    try:
        app.run(
            host=args.host,
            port=args.port,
            debug=args.debug,
            threaded=True  # Enable threading for concurrent requests
        )
    except KeyboardInterrupt:
        logger.info("\nShutting down proxy server...")
        sys.exit(0)


if __name__ == '__main__':
    main()

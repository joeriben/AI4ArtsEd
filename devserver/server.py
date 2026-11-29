#!/usr/bin/env python3
"""
AI4ArtsEd Web Server - Main Entry Point

This is the main entry point for the AI4ArtsEd web server.
It uses the Flask application factory pattern with a modular structure.
"""

import os
import signal
import sys
# config first: it sets the installation's store paths (HF_HOME, TORCH_HOME,
# ...) in the environment, which the model libraries read when my_app imports
# them.
from config import HOST, PORT as DEFAULT_PORT, THREADS, TRUSTED_PROXY
from waitress import serve
from my_app import create_app


def proxy_settings(trusted_proxy):
    """Waitress' proxy settings: X-Forwarded-Proto believed from one peer.

    An empty TRUSTED_PROXY believes no peer, and waitress clears the header
    from all of them (its default since 3.0).
    """
    if not trusted_proxy:
        return {}
    return {
        'trusted_proxy': trusted_proxy,
        'trusted_proxy_count': 1,
        'trusted_proxy_headers': {'x-forwarded-proto'},
    }


def main():
    """Main entry point for the server"""
    # Allow port override via environment variable (for dev/prod separation)
    PORT = int(os.getenv('PORT', DEFAULT_PORT))

    # systemd stops this process with SIGTERM, which ends it without the
    # atexit handlers; the gate's measured slot times (services/gpu_model_stats.py)
    # are flushed by one of those, and up to thirty seconds of them were lost
    # per restart. A plain exit runs them.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    # Create Flask app
    app = create_app()

    # This start ended every document job of the last one, and nothing else
    # comes for the raw PDFs those jobs staged.
    from my_app.services.scene_ingest_service import sweep_staging
    sweep_staging()

    # The Forschungsdaten-Aufbewahrung: what was stamped for deletion goes
    # 24 hours after it began, swept now and every ten minutes.
    from my_app.services.research_retention import sweep_in_background
    sweep_in_background()

    # Run the server with Waitress
    print(f"Starting AI4ArtsEd Web Server with Waitress on http://{HOST}:{PORT}")
    print(f"Using {THREADS} threads")
    print("Press Ctrl+C to stop the server")
    
    serve(
        app,
        host=HOST,
        port=PORT,
        threads=THREADS,
        url_scheme='http',
        # Waitress terminates no TLS. HTTPS ends at a reverse proxy on this
        # machine (Caddy in an institution's LAN, cloudflared on the research
        # instance), and its X-Forwarded-Proto is believed from TRUSTED_PROXY
        # alone; waitress clears the header from every other peer. A request
        # that came over HTTPS then has the scheme https, and the session
        # cookie is Secure (my_app/utils/transport_security.py, #173).
        **proxy_settings(TRUSTED_PROXY),
        channel_timeout=600,  # 10 min (default 120s too short for HeartMuLa music generation)
        ident=None  # DS-03: Server-Header unterdruecken
    )


if __name__ == "__main__":
    main()

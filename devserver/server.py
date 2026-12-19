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
from config import (CONNECTION_LIMIT, HOST, MACHINE_PORT, MACHINE_THREADS, PORT as DEFAULT_PORT,
                    THREADS, TRUSTED_PROXY)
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

    # The code of the platform's own ComfyUI nodes as this start finds it: part
    # of what a kept standard output is found again by.
    import threading
    from my_app.services.standard_outputs import read_node_code
    threading.Thread(target=read_node_code, name="node-code", daemon=True).start()

    # The machine listener: the calls of this machine's own services (the GPU
    # lease, the chat proxy of the ComfyUI nodes) on 127.0.0.1 with threads of
    # their own, in this same process, where the gate lives (UCD-615 Stage 2,
    # my_app/utils/machine_listener.py). Where its port cannot be bound, the
    # pages are served on; the services that resolve to this port are refused
    # (the GPU service and the voice service refuse their lease, fail closed),
    # and the line below names the port to free.
    from my_app.utils.machine_listener import start_machine_listener
    try:
        machine = start_machine_listener(app, port=MACHINE_PORT, threads=MACHINE_THREADS)
        print(f"Machine listener on {machine.url} with {MACHINE_THREADS} threads")
    except OSError as e:
        print(f"ERROR: the machine listener could not bind 127.0.0.1:{MACHINE_PORT} ({e}). "
              f"GPU leases and the ComfyUI chat proxy are refused until this port is free "
              f"and the server restarted.", file=sys.stderr)

    # Run the server with Waitress
    print(f"Starting AI4ArtsEd Web Server with Waitress on http://{HOST}:{PORT}")
    print(f"Using {THREADS} threads, at most {CONNECTION_LIMIT} connections")
    print("Press Ctrl+C to stop the server")

    serve(
        app,
        host=HOST,
        port=PORT,
        threads=THREADS,
        connection_limit=CONNECTION_LIMIT,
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

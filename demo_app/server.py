"""
Simple HTTP server to serve the demo app HTML files.
Simulates a real web application for testing purposes.
"""

import http.server
import socketserver
import os
import threading
import time


class DemoAppHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.dirname(os.path.abspath(__file__)), **kwargs)

    def log_message(self, format, *args):
        # Suppress default access logs for cleaner output
        pass


def start_server(port: int = 8765, version: str = "v1") -> threading.Thread:
    """
    Start the demo app server.

    Args:
        port: Port to listen on
        version: 'v1' serves index.html (original), 'v2' serves index_v2.html (broken)

    Returns:
        Thread running the server
    """
    handler = DemoAppHandler

    # Swap index.html if we want v2 (simulates a deployment that breaks tests)
    demo_dir = os.path.dirname(os.path.abspath(__file__))
    if version == "v2":
        # Copy v2 as the active index
        import shutil
        shutil.copy(
            os.path.join(demo_dir, "index_v2.html"),
            os.path.join(demo_dir, "index.html.bak_original")
        )
        shutil.copy(
            os.path.join(demo_dir, "index_v2.html"),
            os.path.join(demo_dir, "index.html")
        )

    server = socketserver.TCPServer(("", port), handler)
    server.allow_reuse_address = True

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"[Demo App] Server running at http://localhost:{port} (version: {version})")
    return thread, server


def restore_original(demo_dir: str = None):
    """Restore original index.html after v2 testing."""
    if demo_dir is None:
        demo_dir = os.path.dirname(os.path.abspath(__file__))
    backup = os.path.join(demo_dir, "index.html.bak_original")
    if os.path.exists(backup):
        import shutil
        shutil.copy(backup, os.path.join(demo_dir, "index.html"))
        os.remove(backup)
        print("[Demo App] Restored original index.html")


if __name__ == "__main__":
    import sys
    version = sys.argv[1] if len(sys.argv) > 1 else "v1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
    thread, server = start_server(port=port, version=version)
    print(f"[Demo App] Serving at http://localhost:{port}")
    print("[Demo App] Press Ctrl+C to stop")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.shutdown()
        if version == "v2":
            restore_original()
        print("[Demo App] Server stopped.")

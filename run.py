#!/usr/bin/env python3
"""Run Warp Tuner on your own computer and open it in your browser.

    python run.py              # start and open the browser
    python run.py --no-browser # start without opening a browser
    python run.py --port 5001  # pick a port (default: a free one)

It only listens on 127.0.0.1, so nothing outside your computer can reach it.
Press Ctrl+C (or close the window, for the packaged app) to stop.
"""

import argparse
import socket
import threading
import webbrowser

from werkzeug.serving import make_server

from app import app

HOST = "127.0.0.1"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Run Warp Tuner locally.")
    parser.add_argument("--port", type=int, default=0, help="port to use (default: any free port)")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser window")
    args = parser.parse_args(argv)

    port = args.port or free_port()
    url = f"http://{HOST}:{port}/"
    # No debug mode: Flask's debugger can run code, so it never belongs in a
    # copy that other people download and run.
    server = make_server(HOST, port, app, threaded=True)

    print(f"Warp Tuner is running at {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

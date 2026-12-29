"""Open the local dashboard, starting its server only when necessary."""

import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from threading import Thread
from time import sleep

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}/"


def dashboard_running():
    connection = HTTPConnection(HOST, PORT, timeout=2)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        if response.status == 200 and b"<title>Battle World " in response.read(8192):
            return True
        return None
    except ConnectionRefusedError:
        return False
    except (OSError, HTTPException):
        return None
    finally:
        connection.close()


def open_dashboard():
    print(f"Opening {URL}")
    if not webbrowser.open(URL):
        print(f"Open {URL} manually in your browser.")


def open_when_ready():
    for _ in range(50):
        if dashboard_running():
            open_dashboard()
            return
        sleep(0.2)
    print(f"Dashboard took longer than expected. Try {URL} manually.")


def main():
    running = dashboard_running()
    if running:
        open_dashboard()
        return
    if running is None:
        raise SystemExit(f"Cannot verify Battle World at {URL}. Check port {PORT}.")
    if not Path("frontend/dist/index.html").is_file():
        raise SystemExit("Build the frontend first. See README.md.")

    import uvicorn

    print("Starting Battle World. Press Ctrl+C to stop.")
    Thread(target=open_when_ready, daemon=True).start()
    uvicorn.run("battle_world.api:app", host=HOST, port=PORT)


if __name__ == "__main__":
    main()

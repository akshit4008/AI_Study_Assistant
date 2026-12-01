"""Main Flask application factory and entrypoint for AI-Based Study Assistant."""

import os
import socket
import threading
import time
import urllib.request
import webbrowser
from flask import Flask, jsonify, render_template
from config import Config
from database import db
from database.seed import ensure_demo_user
from routes import register_blueprints


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    register_blueprints(app)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "AI-Based Study Assistant"}), 200

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            ensure_demo_user()

    return app


app = create_app()


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _open_browser_when_ready(url: str) -> None:
    for _ in range(40):
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1) as resp:
                if resp.status == 200:
                    webbrowser.open(url)
                    return
        except Exception:
            time.sleep(0.35)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    open_browser = os.getenv("OPEN_BROWSER", "0") == "1"
    url = f"http://127.0.0.1:{port}"

    if _is_port_open("127.0.0.1", port):
        print(f"StudyPulse AI is already running at {url}")
        if open_browser:
            webbrowser.open(url)
    else:
        if open_browser and (not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true"):
            threading.Thread(target=_open_browser_when_ready, args=(url,), daemon=True).start()
        app.run(host="127.0.0.1", port=port, debug=debug)

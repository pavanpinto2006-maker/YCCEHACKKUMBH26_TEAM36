
from pathlib import Path

from flask import Flask, jsonify, render_template, request


# Find the main MED04 project directory
BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static")
    )

    app.config.update(
        TESTING=False,
        JSON_SORT_KEYS=False
    )

    if test_config:
        app.config.update(test_config)

    # Main dashboard
    @app.route("/")
    def home():
        return render_template("index.html")

    # Backend health check
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "project": "MED-04",
            "name": "Two-Way Indian Sign Language Telehealth Bridge",
            "status": "running",
            "version": "0.1.0"
        })

    # Demonstration communication endpoint
    @app.route("/api/consultation", methods=["POST"])
    def consultation():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "message": "Invalid JSON request."
            }), 400

        message = data.get("message", "")

        if not isinstance(message, str) or not message.strip():
            return jsonify({
                "success": False,
                "message": "Please enter a valid message."
            }), 400

        return jsonify({
            "success": True,
            "received_message": message.strip(),
            "mode": "demonstration",
            "note": "This is not an actual ISL translation."
        })

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )

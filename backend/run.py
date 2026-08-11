"""
Local development entrypoint.

    python run.py

For production, use the WSGI entrypoint (wsgi.py) with a real server:

    gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
"""

import os

from app import create_app
from app.extensions import socketio

app = create_app(os.getenv("FLASK_ENV", "development"))

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    socketio.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=debug, allow_unsafe_werkzeug=True)


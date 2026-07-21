"""
Production WSGI entrypoint.

    gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
"""

import os

from app import create_app

app = create_app(os.getenv("FLASK_ENV", "production"))

if __name__ == "__main__":
    app.run()

"""Production WSGI application entrypoint for ConfigWatch."""

from app import create_app

application = create_app()

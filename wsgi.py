"""WSGI entry point for Waffler.Click."""
from app import create_app

application = create_app()

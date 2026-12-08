"""Development-only entry point. Do not use Flask's dev server in production."""
from wsgi import application

if __name__ == "__main__":
    application.run(host="127.0.0.1", port=5000, debug=True)

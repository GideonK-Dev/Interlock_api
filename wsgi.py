import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app import app as application

# Middleware to strip /api prefix for Flask routing
class ScriptNameMiddleware:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        script_name = '/api'
        if environ.get('PATH_INFO', '').startswith(script_name):
            environ['SCRIPT_NAME'] = script_name
            environ['PATH_INFO'] = environ['PATH_INFO'][len(script_name):] or '/'
        return self.app(environ, start_response)

application.wsgi_app = ScriptNameMiddleware(application.wsgi_app)
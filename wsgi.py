import traceback
import json
from main import main

def application(environ, start_response):

    try:
        data = main()
        status = "200 OK"; content_type = "application/json"
        body = json.dumps(data)
    except Exception as e:
        status = "500 Internal Server Error"; content_type = "text/plain"
        body = traceback.format_exc()

    start_response(status + " ", [('Content-type', content_type)])
    return [body.encode('utf-8') if isinstance(body, str) else body]

if __name__ == '__main__':

    import sys
    import gunicorn.app.wsgiapp

    sys.argv = ["gunicorn", "-b", "0.0.0.0:8080", "wsgi:application"]
    gunicorn.app.wsgiapp.run()
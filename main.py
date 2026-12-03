import os, traceback
from flask import Flask

os.chdir(os.environ.get('ANDROID_PRIVATE', os.path.dirname(os.path.abspath(__file__))))

try:
    from app import app, init_db
    init_db()
except Exception:
    err = traceback.format_exc()
    app = Flask(__name__)
    @app.route('/')
    def show_err():
        return f"<pre style='direction:ltr;padding:20px;font-size:14px;'>{err}</pre>"

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)

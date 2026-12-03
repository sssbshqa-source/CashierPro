import os, traceback
from flask import Flask

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.environ.get('ANDROID_PRIVATE', APP_DIR)

try:
    import app as cashier_module
    cashier_module.app.template_folder = os.path.join(APP_DIR, 'templates')
    if os.path.exists(os.path.join(APP_DIR, 'static')):
        cashier_module.app.static_folder = os.path.join(APP_DIR, 'static')
    os.chdir(DB_DIR)
    cashier_module.init_db()
    app = cashier_module.app
except Exception:
    err = traceback.format_exc()
    app = Flask(__name__)
    @app.route('/')
    def show_err():
        return f"<pre style='direction:ltr;padding:20px;font-size:14px;'>{err}</pre>"

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

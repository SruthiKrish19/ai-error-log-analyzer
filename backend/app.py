import os
from flask import Flask
from flask_cors import CORS
from error.router import error_blueprint
from dashboard.router import dashboard_blueprint
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8000", "http://127.0.0.1:8000"])


@app.get("/")
def hello():
    return {"status": "ok", "mock_mode": os.getenv('USE_MOCK_DATA', 'false').lower() == 'true'}


@app.get("/seed")
def seed():
    """Seed databases with mock data for demo purposes."""
    from mock_data import seed_mock_databases
    seed_mock_databases()
    return {"status": "success", "message": "Databases seeded with mock data"}


app.register_blueprint(blueprint=error_blueprint, url_prefix='/error')
app.register_blueprint(blueprint=dashboard_blueprint, url_prefix='/dashboard')

if __name__ == "__main__":
    # Auto-seed mock data on startup if databases don't exist
    if os.getenv('USE_MOCK_DATA', 'false').lower() == 'true':
        if not os.path.exists('error_requests.db') or not os.path.exists('request_logs.db'):
            from mock_data import seed_mock_databases
            seed_mock_databases()
            print("Mock databases seeded on startup")

    app.run(host='127.0.0.1', port=5000, debug=True)

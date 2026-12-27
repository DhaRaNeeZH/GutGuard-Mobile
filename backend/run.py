"""GutGuard Mobile — Backend Server Entry Point (Backend Folder Copy)."""
import sys
from pathlib import Path

# Add project root and backend to sys.path
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
for p in (PROJECT_ROOT, BACKEND_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

try:
    from backend.app import create_app
except ImportError:
    from app import create_app

app = create_app()

if __name__ == "__main__":
    host = app.config.get("HOST", "0.0.0.0")
    port = app.config.get("PORT", 5000)
    print(f"[GutGuard Mobile] Starting server at http://{host}:{port}")
    print(f"[GutGuard Mobile] Health check: http://127.0.0.1:{port}/api/health")
    app.run(host=host, port=port, debug=True)

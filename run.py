"""GutGuard Mobile — Backend Server Entry Point.

Binds to 0.0.0.0:5000 so the Android emulator (10.0.2.2:5000)
and physical phones on the local network can connect.
"""
import sys
from pathlib import Path

# Ensure backend directory is in sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
BACKEND_DIR = BASE_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from backend.app import create_app

app = create_app()

if __name__ == "__main__":
    host = app.config.get("HOST", "0.0.0.0")
    port = app.config.get("PORT", 5000)
    print(f"[GutGuard Mobile] Starting server at http://{host}:{port}")
    print(f"[GutGuard Mobile] Health check available at: http://127.0.0.1:{port}/api/health")
    print(f"[GutGuard Mobile] Android Emulator address: http://10.0.2.2:{port}/api/health")
    app.run(host=host, port=port, debug=True)

"""GutGuard Mobile — Flask Extensions.

Instantiates extensions to prevent circular import issues.
Centrally enforces a single shared instance whether imported as 'app.extensions'
or 'backend.app.extensions'.
"""
import sys
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS

# Check if extensions have already been instantiated under an alternate import path
_existing = sys.modules.get("backend.app.extensions") or sys.modules.get("app.extensions")

if _existing is not None and hasattr(_existing, "db"):
    db = _existing.db
    migrate = _existing.migrate
    jwt = _existing.jwt
    cors = _existing.cors
else:
    db = SQLAlchemy()
    migrate = Migrate()
    jwt = JWTManager()
    cors = CORS()

# Ensure both module aliases point to the active extensions module
sys.modules.setdefault("app.extensions", sys.modules[__name__])
sys.modules.setdefault("backend.app.extensions", sys.modules[__name__])

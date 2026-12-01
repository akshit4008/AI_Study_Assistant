"""Flask Blueprint registration for AI-Based Study Assistant."""

from routes.auth import auth_bp
from routes.academic import academic_bp
from routes.planner import planner_bp
from routes.progress import progress_bp
from routes.assistant import assistant_bp


def register_blueprints(app) -> None:
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(academic_bp, url_prefix="/api")
    app.register_blueprint(planner_bp, url_prefix="/api")
    app.register_blueprint(progress_bp, url_prefix="/api")
    app.register_blueprint(assistant_bp, url_prefix="/api")

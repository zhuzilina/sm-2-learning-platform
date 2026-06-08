"""考研错题复习与知识点学习自动化系统 — Flask 应用工厂"""
import os

from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy

from app.config import Config

db = SQLAlchemy()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # 确保 instance 目录存在
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    db.init_app(app)

    # 注册蓝图
    from app.routes.knowledge_points import bp as kp_bp
    from app.routes.wrong_questions import bp as wq_bp
    from app.routes.daily_logs import bp as dl_bp
    from app.routes.reviews import bp as review_bp
    from app.routes.subjects import bp as subjects_bp
    from app.routes.modules import bp as modules_bp
    from app.routes.books import bp as books_bp
    from app.routes.error_types import bp as et_bp
    from app.routes.skills import bp as skills_bp

    app.register_blueprint(kp_bp, url_prefix="/api/knowledge-points")
    app.register_blueprint(wq_bp, url_prefix="/api/wrong-questions")
    app.register_blueprint(dl_bp, url_prefix="/api/daily-logs")
    app.register_blueprint(review_bp, url_prefix="/api/reviews")
    app.register_blueprint(subjects_bp, url_prefix="/api/subjects")
    app.register_blueprint(modules_bp, url_prefix="/api/modules")
    app.register_blueprint(books_bp, url_prefix="/api/books")
    app.register_blueprint(et_bp, url_prefix="/api/error-types")
    app.register_blueprint(skills_bp, url_prefix="/api/skills")

    # 创建数据库表
    with app.app_context():
        from app.models import knowledge_point, wrong_question, daily_log  # noqa
        from app.models import subject, module  # noqa
        from app.models import book  # noqa
        from app.models import error_type  # noqa
        from app.models import skill  # noqa

        db.create_all()

    # ----- 生产环境：服务前端静态文件 -----
    # 前端构建产物目录（Docker 内路径 /app/frontend-dist）
    frontend_dist = os.path.join(app.root_path, "..", "frontend-dist")
    if os.path.isdir(frontend_dist):

        @app.route("/")
        def serve_index():
            return send_from_directory(frontend_dist, "index.html")

        @app.route("/assets/<path:filename>")
        def serve_assets(filename):
            return send_from_directory(
                os.path.join(frontend_dist, "assets"), filename
            )

        # Vue Router history 模式兜底：所有非 API 路由返回 index.html
        @app.route("/<path:path>")
        def serve_spa(path):
            if path.startswith("api/"):
                return {"code": 404, "msg": "Not found"}, 404
            return send_from_directory(frontend_dist, "index.html")

    return app

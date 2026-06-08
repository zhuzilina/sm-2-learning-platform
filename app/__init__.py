"""考研错题复习与知识点学习自动化系统 — Flask 应用工厂"""
import os
from datetime import timedelta

from flask import Flask, session, jsonify, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy

from app.config import Config

db = SQLAlchemy()


def _load_secret_key():
    """从 .env 文件加载 SECRET_KEY"""
    env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line.startswith("SECRET_KEY="):
                    return line.split("=", 1)[1].strip()
    return os.environ.get("SECRET_KEY", "dev-default-insecure-key")


LOGIN_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>SM-2 学习平台</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{min-height:100vh;display:flex;align-items:center;justify-content:center;
  background:#f5f5f9;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.login-card{background:#fff;padding:40px 36px;border-radius:12px;box-shadow:0 4px 24px rgba(0,0,0,.08);
  text-align:center;width:340px;max-width:90vw}
.logo{font-size:48px;margin-bottom:8px}
h1{font-size:20px;color:#1e293b;margin-bottom:4px}
.sub{font-size:13px;color:#94a3b8;margin-bottom:24px}
.input-wrap{margin-bottom:16px}
.input-wrap input{width:100%;padding:12px 14px;border:1px solid #e2e8f0;border-radius:8px;
  font-size:16px;outline:none;transition:border-color .2s}
.input-wrap input:focus{border-color:#6366f1;box-shadow:0 0 0 3px rgba(99,102,241,.15)}
.btn{width:100%;padding:12px;border:none;border-radius:8px;background:#6366f1;color:#fff;
  font-size:16px;font-weight:600;cursor:pointer;transition:opacity .2s}
.btn:hover{opacity:.85}
.btn:disabled{opacity:.5}
.error{color:#ef4444;font-size:13px;margin-top:8px;display:none}
.loading{display:none;align-items:center;justify-content:center;gap:6px;margin-top:12px;font-size:13px;color:#94a3b8}
.spinner{width:16px;height:16px;border:2px solid #e2e8f0;border-top-color:#6366f1;border-radius:50%;animation:spin .6s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
</style>
</head>
<body>
<div class="login-card">
  <div class="logo">📚</div>
  <h1>SM-2 学习平台</h1>
  <p class="sub">请输入访问密码</p>
  <div class="input-wrap">
    <input id="pw" type="password" placeholder="密码" autofocus
      onkeydown="if(event.key==='Enter')login()">
  </div>
  <button class="btn" id="btn" onclick="login()">解锁</button>
  <div class="loading" id="loading"><div class="spinner"></div>验证中...</div>
  <div class="error" id="error"></div>
</div>
<script>
async function login(){
  const pw=document.getElementById('pw'),btn=document.getElementById('btn'),
    err=document.getElementById('error'),loading=document.getElementById('loading');
  if(!pw.value.trim()){err.textContent='请输入密码';err.style.display='block';return}
  btn.disabled=true;err.style.display='none';loading.style.display='flex';
  try{
    const r=await fetch('/api/auth/login',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({password:pw.value})});
    const d=await r.json();
    if(d.code===0){window.location.reload()}
    else{err.textContent=d.msg||'密码错误';err.style.display='block'}
  }catch(e){err.textContent='网络错误';err.style.display='block'}
  finally{btn.disabled=false;loading.style.display='none'}
}
</script>
</body>
</html>"""


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # 会话配置
    app.secret_key = _load_secret_key()
    app.config["SESSION_PERMANENT"] = True
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)

    # 确保 instance 目录存在
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    db.init_app(app)

    # 注册蓝图（auth 必须在最前）
    from app.routes.auth import bp as auth_bp
    from app.routes.knowledge_points import bp as kp_bp
    from app.routes.wrong_questions import bp as wq_bp
    from app.routes.daily_logs import bp as dl_bp
    from app.routes.reviews import bp as review_bp
    from app.routes.subjects import bp as subjects_bp
    from app.routes.modules import bp as modules_bp
    from app.routes.books import bp as books_bp
    from app.routes.error_types import bp as et_bp
    from app.routes.skills import bp as skills_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")

    # ---- 认证检查（除 auth 外所有 API 都需要登录） ----
    from app.routes.auth import is_authenticated

    @app.before_request
    def check_auth():
        # 跳过非 API 路径
        if not request.path.startswith("/api/"):
            return
        # 跳过 auth 自身的端点
        if request.path.startswith("/api/auth/"):
            return
        if not is_authenticated():
            return jsonify({"code": 401, "msg": "未登录"}), 401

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
    frontend_dist = os.path.join(app.root_path, "..", "frontend-dist")
    if os.path.isdir(frontend_dist):

        @app.route("/")
        def serve_index():
            if not is_authenticated():
                return LOGIN_PAGE
            return send_from_directory(frontend_dist, "index.html")

        @app.route("/assets/<path:filename>")
        def serve_assets(filename):
            if not is_authenticated():
                return LOGIN_PAGE
            return send_from_directory(
                os.path.join(frontend_dist, "assets"), filename
            )

        @app.route("/<path:path>")
        def serve_spa(path):
            if path.startswith("api/"):
                return {"code": 404, "msg": "Not found"}, 404
            if not is_authenticated():
                return LOGIN_PAGE
            return send_from_directory(frontend_dist, "index.html")

    return app

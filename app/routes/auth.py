"""系统访问认证 API

密码不通过明文传输：前端提交密码 → 后端 werkzeug 哈希比对。
认证通过后将状态存入 Flask session（签名 cookie）。
"""
import os

from flask import Blueprint, jsonify, request, session

bp = Blueprint("auth", __name__)

AUTH_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".password_hash",
)


def _load_password_hash() -> str | None:
    """从文件读取密码哈希"""
    try:
        with open(AUTH_FILE) as f:
            return f.read().strip()
    except (FileNotFoundError, OSError):
        return None


def is_authenticated() -> bool:
    """检查当前会话是否已认证"""
    return session.get("authenticated", False)


@bp.route("/login", methods=["POST"])
def login():
    """密码验证登录

    请求体: { "password": "用户输入的密码" }
    成功 → 设置 session + 返回 token, 失败 → 401
    """
    data = request.get_json()
    if not data or "password" not in data:
        return jsonify({"code": 400, "msg": "缺少 password 字段"}), 400

    pwhash = _load_password_hash()
    if not pwhash:
        return jsonify({"code": 500, "msg": "系统未部署：密码未设置"}), 500

    try:
        from werkzeug.security import check_password_hash

        if check_password_hash(pwhash, data["password"]):
            session["authenticated"] = True
            session.permanent = True  # 使用 permanent_session_lifetime
            return jsonify({"code": 0, "msg": "登录成功"})
        else:
            return jsonify({"code": 401, "msg": "密码错误"}), 401
    except Exception as e:
        return jsonify({"code": 500, "msg": f"验证失败: {e}"}), 500


@bp.route("/logout", methods=["POST"])
def logout():
    """注销"""
    session.clear()
    return jsonify({"code": 0, "msg": "已注销"})


@bp.route("/status", methods=["GET"])
def auth_status():
    """检查认证状态"""
    return jsonify({
        "code": 0,
        "data": {
            "authenticated": is_authenticated(),
            "has_password": _load_password_hash() is not None,
        },
    })

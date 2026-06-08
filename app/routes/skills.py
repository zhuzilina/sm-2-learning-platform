"""技巧 API 路由

【新增 v1.0】
CRUD + 搜索，与 error_types.py 对称结构。
"""
from flask import Blueprint, jsonify, request

from app import db
from app.models.skill import Skill

bp = Blueprint("skills", __name__)


@bp.route("/", methods=["GET"])
def list_skills():
    """获取技巧列表"""
    skills = Skill.query.order_by(Skill.name.asc()).all()
    return jsonify({
        "code": 0,
        "data": [s.to_dict() for s in skills],
        "total": len(skills),
    })


@bp.route("/<int:skill_id>", methods=["GET"])
def get_skill(skill_id):
    """获取单个技巧"""
    skill = Skill.query.get_or_404(skill_id)
    return jsonify({"code": 0, "data": skill.to_dict()})


@bp.route("/", methods=["POST"])
def create_skill():
    """创建技巧"""
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    name = data.get("name", "").strip()
    if not name:
        return jsonify({"code": 400, "msg": "名称不能为空"}), 400

    existing = Skill.query.filter(Skill.name == name).first()
    if existing:
        return jsonify({"code": 400, "msg": "该技巧已存在"}), 400

    skill = Skill(name=name)
    db.session.add(skill)
    db.session.commit()

    return jsonify({"code": 0, "data": skill.to_dict(), "msg": "技巧创建成功"}), 201


@bp.route("/<int:skill_id>", methods=["PUT"])
def update_skill(skill_id):
    """更新技巧名称"""
    skill = Skill.query.get_or_404(skill_id)
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    name = data.get("name", "").strip()
    if not name:
        return jsonify({"code": 400, "msg": "名称不能为空"}), 400

    existing = Skill.query.filter(Skill.name == name, Skill.id != skill_id).first()
    if existing:
        return jsonify({"code": 400, "msg": "该技巧已存在"}), 400

    skill.name = name
    db.session.commit()

    return jsonify({"code": 0, "data": skill.to_dict(), "msg": "技巧更新成功"})


@bp.route("/<int:skill_id>", methods=["DELETE"])
def delete_skill(skill_id):
    """删除技巧（中间表记录因 ON DELETE CASCADE 自动清理）"""
    skill = Skill.query.get_or_404(skill_id)
    db.session.delete(skill)
    db.session.commit()
    return jsonify({"code": 0, "msg": "技巧已删除"})


@bp.route("/search", methods=["GET"])
def search_skills():
    """搜索技巧（用于 Mention 联想）

    查询参数 q 为空时返回使用次数最多的前 10 个技巧。
    """
    from sqlalchemy import func as sa_func
    from app.models.wrong_question import question_skill_mapper

    q = request.args.get("q", "").strip()

    query = db.session.query(
        Skill.id,
        Skill.name,
        sa_func.count(question_skill_mapper.c.question_id).label("usage_count"),
    ).outerjoin(
        question_skill_mapper,
        Skill.id == question_skill_mapper.c.skill_id,
    ).group_by(Skill.id)

    if q:
        query = query.filter(Skill.name.contains(q))

    rows = query.order_by(sa_func.count(question_skill_mapper.c.question_id).desc()).limit(10).all()

    return jsonify({
        "code": 0,
        "data": [{"id": r.id, "name": r.name} for r in rows],
    })

"""错误类型 API 路由"""
from flask import Blueprint, jsonify, request

from app import db
from app.models.error_type import ErrorType

bp = Blueprint("error_types", __name__)


@bp.route("/", methods=["GET"])
def list_error_types():
    """获取错误类型列表"""
    ets = ErrorType.query.order_by(ErrorType.name.asc()).all()
    return jsonify({
        "code": 0,
        "data": [et.to_dict() for et in ets],
        "total": len(ets),
    })


@bp.route("/<int:et_id>", methods=["GET"])
def get_error_type(et_id):
    """获取单个错误类型"""
    et = ErrorType.query.get_or_404(et_id)
    return jsonify({"code": 0, "data": et.to_dict()})


@bp.route("/", methods=["POST"])
def create_error_type():
    """创建错误类型"""
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    name = data.get("name", "").strip()
    if not name:
        return jsonify({"code": 400, "msg": "名称不能为空"}), 400

    existing = ErrorType.query.filter(ErrorType.name == name).first()
    if existing:
        return jsonify({"code": 400, "msg": "该错误类型已存在"}), 400

    et = ErrorType(name=name)
    db.session.add(et)
    db.session.commit()

    return jsonify({"code": 0, "data": et.to_dict(), "msg": "错误类型创建成功"}), 201


@bp.route("/<int:et_id>", methods=["PUT"])
def update_error_type(et_id):
    """更新错误类型名称"""
    et = ErrorType.query.get_or_404(et_id)
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    name = data.get("name", "").strip()
    if not name:
        return jsonify({"code": 400, "msg": "名称不能为空"}), 400

    existing = ErrorType.query.filter(ErrorType.name == name, ErrorType.id != et_id).first()
    if existing:
        return jsonify({"code": 400, "msg": "该错误类型已存在"}), 400

    et.name = name
    db.session.commit()

    return jsonify({"code": 0, "data": et.to_dict(), "msg": "错误类型更新成功"})


@bp.route("/<int:et_id>", methods=["DELETE"])
def delete_error_type(et_id):
    """删除错误类型（中间表记录因 ON DELETE CASCADE 自动清理）"""
    et = ErrorType.query.get_or_404(et_id)
    db.session.delete(et)
    db.session.commit()
    return jsonify({"code": 0, "msg": "错误类型已删除"})


@bp.route("/search", methods=["GET"])
def search_error_types():
    """搜索错误类型（用于 Mention 联想）

    查询参数 q 为空时返回使用次数最多的前 10 个错误类型。
    """
    from sqlalchemy import func as sa_func
    from app.models.wrong_question import question_et_mapper

    q = request.args.get("q", "").strip()

    query = db.session.query(
        ErrorType.id,
        ErrorType.name,
        sa_func.count(question_et_mapper.c.question_id).label("usage_count"),
    ).outerjoin(
        question_et_mapper,
        ErrorType.id == question_et_mapper.c.et_id,
    ).group_by(ErrorType.id)

    if q:
        query = query.filter(ErrorType.name.contains(q))

    rows = query.order_by(sa_func.count(question_et_mapper.c.question_id).desc()).limit(10).all()

    return jsonify({
        "code": 0,
        "data": [{"id": r.id, "name": r.name} for r in rows],
    })

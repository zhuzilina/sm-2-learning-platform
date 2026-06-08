"""模块 API 路由"""
from flask import Blueprint, jsonify, request

from app import db
from app.models.module import Module

bp = Blueprint("modules", __name__)


@bp.route("/", methods=["GET"])
def list_modules():
    """获取模块列表，支持按科目筛选"""
    subject_id = request.args.get("subject_id")

    query = Module.query
    if subject_id:
        query = query.filter(Module.subject_id == int(subject_id))

    modules = query.order_by(Module.name).all()
    return jsonify({
        "code": 0,
        "data": [m.to_dict() for m in modules],
        "total": len(modules),
    })


@bp.route("/<int:module_id>", methods=["GET"])
def get_module(module_id):
    """获取单个模块详情"""
    module = Module.query.get_or_404(module_id)
    return jsonify({"code": 0, "data": module.to_dict()})


@bp.route("/", methods=["POST"])
def create_module():
    """创建模块"""
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    for field in ["name", "subject_id"]:
        if field not in data:
            return jsonify({"code": 400, "msg": f"缺少必填字段: {field}"}), 400

    # 检查同一科目下是否重名
    existing = Module.query.filter_by(name=data["name"], subject_id=data["subject_id"]).first()
    if existing:
        return jsonify({"code": 400, "msg": f"该科目下模块「{data['name']}」已存在"}), 400

    module = Module(name=data["name"], subject_id=data["subject_id"])
    db.session.add(module)
    db.session.commit()

    return jsonify({"code": 0, "data": module.to_dict(), "msg": "模块创建成功"}), 201


@bp.route("/<int:module_id>", methods=["PUT"])
def update_module(module_id):
    """更新模块名称"""
    module = Module.query.get_or_404(module_id)
    data = request.get_json()
    if not data or "name" not in data:
        return jsonify({"code": 400, "msg": "缺少必填字段: name"}), 400

    # 检查同一科目下是否重名
    existing = Module.query.filter_by(name=data["name"], subject_id=module.subject_id).first()
    if existing and existing.id != module_id:
        return jsonify({"code": 400, "msg": f"该科目下模块「{data['name']}」已存在"}), 400

    module.name = data["name"]
    db.session.commit()

    return jsonify({"code": 0, "data": module.to_dict(), "msg": "模块更新成功"})


@bp.route("/<int:module_id>", methods=["DELETE"])
def delete_module(module_id):
    """删除模块（知识点 module_id 设为 NULL）"""
    module = Module.query.get_or_404(module_id)
    db.session.delete(module)
    db.session.commit()
    return jsonify({"code": 0, "msg": "模块已删除"})

"""知识点 API 路由

【知识点重构 v3.0】
- subject/module 自由文本 → subject_id/module_id 外键
- is_completed 布尔值 → status 三态字符串
"""
from datetime import date

from flask import Blueprint, jsonify, request

from app import db
from app.models import KnowledgePoint, Subject, Module
from app.routes.subjects import _calc_subject_score_progress

bp = Blueprint("knowledge_points", __name__)


@bp.route("/", methods=["GET"])
def list_knowledge_points():
    """获取知识点列表，支持按科目/模块/状态筛选"""
    subject_id = request.args.get("subject_id")
    module_id = request.args.get("module_id")
    status = request.args.get("status")

    query = KnowledgePoint.query
    if subject_id:
        query = query.filter(KnowledgePoint.subject_id == int(subject_id))
    if module_id:
        query = query.filter(KnowledgePoint.module_id == int(module_id))
    if status:
        query = query.filter(KnowledgePoint.status == status)

    points = query.order_by(Subject.name, Module.name).join(
        Subject, KnowledgePoint.subject_id == Subject.id, isouter=True
    ).join(Module, KnowledgePoint.module_id == Module.id, isouter=True).all()
    return jsonify({
        "code": 0,
        "data": [p.to_dict() for p in points],
        "total": len(points),
    })


@bp.route("/<int:kp_id>", methods=["GET"])
def get_knowledge_point(kp_id):
    """获取单个知识点详情"""
    kp = KnowledgePoint.query.get_or_404(kp_id)
    return jsonify({"code": 0, "data": kp.to_dict()})


@bp.route("/", methods=["POST"])
def create_knowledge_point():
    """创建知识点"""
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    required = ["name"]
    for field in required:
        if field not in data:
            return jsonify({"code": 400, "msg": f"缺少必填字段: {field}"}), 400

    kp = KnowledgePoint(
        subject_id=data.get("subject_id"),
        module_id=data.get("module_id"),
        name=data["name"],
        weight=data.get("weight", 1),
        status="not_started",  # 创建时固定为"待复习"，由系统自动推进状态
    )
    db.session.add(kp)
    db.session.commit()

    return jsonify({"code": 0, "data": kp.to_dict(), "msg": "知识点创建成功"}), 201


@bp.route("/<int:kp_id>", methods=["PUT"])
def update_knowledge_point(kp_id):
    """更新知识点"""
    kp = KnowledgePoint.query.get_or_404(kp_id)
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    for field in ["subject_id", "module_id", "name", "weight"]:
        if field in data:
            setattr(kp, field, data[field])

    # 处理状态
    if "status" in data:
        kp.status = data["status"]
        if data["status"] == "completed":
            kp.completed_at = date.today()
        elif data["status"] in ("not_started", "in_progress"):
            kp.completed_at = None

    db.session.commit()
    return jsonify({"code": 0, "data": kp.to_dict(), "msg": "知识点更新成功"})


@bp.route("/<int:kp_id>", methods=["DELETE"])
def delete_knowledge_point(kp_id):
    """删除知识点（中间表关联记录因 ON DELETE CASCADE 自动清除，错题本身不受影响）"""
    kp = KnowledgePoint.query.get_or_404(kp_id)
    db.session.delete(kp)
    db.session.commit()
    return jsonify({"code": 0, "msg": "知识点已删除"})


@bp.route("/progress", methods=["GET"])
def get_progress():
    """获取总体学习进度（含分数进度）

    知识点维度: 已完成知识点权重 / 总权重
    分数维度: 各科目已获得分数 / 各科目目标分之和
    """
    # ---- 知识点维度（保留兼容） ----
    total_weight = db.session.query(
        db.func.coalesce(db.func.sum(KnowledgePoint.weight), 0)
    ).scalar()
    completed_weight = db.session.query(
        db.func.coalesce(db.func.sum(KnowledgePoint.weight), 0)
    ).filter(KnowledgePoint.status == "completed").scalar()

    total_count = KnowledgePoint.query.count()
    completed_count = KnowledgePoint.query.filter(
        KnowledgePoint.status == "completed"
    ).count()

    kp_progress_pct = round((completed_weight / total_weight * 100), 1) if total_weight > 0 else 0

    # ---- 分数维度 ----
    subjects = Subject.query.order_by(Subject.name).all()
    total_target = 0
    total_earned = 0
    subject_scores = []
    for s in subjects:
        sp = _calc_subject_score_progress(s.id)
        subject_scores.append({
            "subject_id": sp["subject_id"],
            "subject_name": sp["subject_name"],
            "target_score": sp["target_score"],
            "earned_score": sp["earned_score"],
            "progress_percentage": sp["progress_percentage"],
        })
        total_target += sp["target_score"]
        total_earned += sp["earned_score"]

    overall_score_pct = round(total_earned / total_target * 100, 1) if total_target > 0 else 0

    return jsonify({
        "code": 0,
        "data": {
            # 知识点维度（向后兼容）
            "total_knowledge_points": total_count,
            "completed_knowledge_points": completed_count,
            "total_weight": total_weight,
            "completed_weight": completed_weight,
            "progress_percentage": kp_progress_pct,
            "remaining_actions": total_weight - completed_weight,
            # 分数维度
            "score_progress": {
                "subjects": subject_scores,
                "total_target": total_target,
                "total_earned": round(total_earned, 1),
                "overall_progress": overall_score_pct,
            },
        },
    })


# -------------------- 搜索联想 --------------------


@bp.route("/search", methods=["GET"])
def search_knowledge_points():
    """搜索知识点（用于 Mention 联想）

    查询参数 q 为空时返回使用次数最多的前 10 个知识点。
    有 q 时按名称模糊匹配并排序。
    """
    from sqlalchemy import func as sa_func
    from app.models.wrong_question import question_kp_mapper

    q = request.args.get("q", "").strip()
    subject_id = request.args.get("subject_id")

    query = db.session.query(
        KnowledgePoint.id,
        KnowledgePoint.name,
        KnowledgePoint.subject_id,
        sa_func.count(question_kp_mapper.c.question_id).label("usage_count"),
    ).outerjoin(
        question_kp_mapper,
        KnowledgePoint.id == question_kp_mapper.c.kp_id,
    ).group_by(KnowledgePoint.id)

    # 可选：按名称搜索
    if q:
        query = query.filter(KnowledgePoint.name.contains(q))

    # 可选：按科目过滤
    if subject_id:
        query = query.filter(KnowledgePoint.subject_id == int(subject_id))

    rows = query.order_by(sa_func.count(question_kp_mapper.c.question_id).desc()).limit(10).all()

    kp_ids = [r.id for r in rows]
    subjects = {s.id: s.name for s in Subject.query.filter(Subject.id.in_(kp_ids)).all()} if kp_ids else {}

    return jsonify({
        "code": 0,
        "data": [{
            "id": r.id,
            "name": r.name,
            "subject_name": subjects.get(r.subject_id),
        } for r in rows],
    })


# -------------------- Excel 批量导入 --------------------


@bp.route("/import-template", methods=["GET"])
def download_kp_template():
    """下载知识点导入模板 (.xlsx)"""
    from app.services.excel_import import generate_kp_template
    from flask import send_file
    import io

    data = generate_kp_template()
    return send_file(
        io.BytesIO(data),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="知识点导入模板.xlsx",
    )


@bp.route("/import-preview", methods=["POST"])
def kp_import_preview():
    """上传知识点 Excel 并返回预览数据"""
    from app.services.excel_import import parse_kp_excel

    if "file" not in request.files:
        return jsonify({"code": 400, "msg": "请上传文件"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"code": 400, "msg": "文件名为空"}), 400

    try:
        rows = parse_kp_excel(file.read())
    except Exception as e:
        return jsonify({"code": 400, "msg": f"文件解析失败: {e}"}), 400

    return jsonify({"code": 0, "data": {"total": len(rows), "rows": rows}})


@bp.route("/import-confirm", methods=["POST"])
def kp_import_confirm():
    """确认导入选中的知识点行"""
    from app.models import Subject, Module

    data = request.get_json()
    if not data or "rows" not in data:
        return jsonify({"code": 400, "msg": "缺少 rows 字段"}), 400

    selected = data["rows"]
    created = 0
    errors = []

    for item in selected:
        name = item.get("name", "").strip()
        if not name:
            errors.append({"row": item.get("row"), "msg": "知识点名称为空"})
            continue

        # 查找或创建科目
        subject_id = None
        if item.get("subject_name"):
            subj = Subject.query.filter_by(name=item["subject_name"]).first()
            if not subj:
                subj = Subject(name=item["subject_name"])
                db.session.add(subj)
                db.session.flush()
            subject_id = subj.id

        # 查找或创建模块
        module_id = None
        if subject_id and item.get("module_name"):
            mod = Module.query.filter_by(name=item["module_name"], subject_id=subject_id).first()
            if not mod:
                mod = Module(name=item["module_name"], subject_id=subject_id)
                db.session.add(mod)
                db.session.flush()
            module_id = mod.id

        kp = KnowledgePoint(
            subject_id=subject_id,
            module_id=module_id,
            name=name,
            weight=item.get("weight", 1),
            status="not_started",
        )
        db.session.add(kp)
        created += 1

    db.session.commit()
    return jsonify({
        "code": 0,
        "data": {"created": created, "errors": errors},
        "msg": f"成功导入 {created} 条知识点",
    })

"""错题索引 API 路由

【多对多重构 v2.0】
- 录入/更新错题时用 kp_ids (列表) 替代原有的 kp_id (单值)
- 筛选时通过中间表 join 实现按知识点过滤

【书名独立管理】
- book_name 自由文本 → book_id FK 引用 books 表
- 筛选时通过 join Book 表实现按书名模糊搜索
"""
from datetime import date

from flask import Blueprint, jsonify, request

from app import db
from app.models.book import Book
from app.models.error_type import ErrorType
from app.models.knowledge_point import KnowledgePoint
from app.models.skill import Skill
from app.models.wrong_question import WrongQuestion, question_kp_mapper
from app.services.sm2 import apply_review, get_due_questions

bp = Blueprint("wrong_questions", __name__)


# -------------------- 知识点状态自动同步 --------------------


def _sync_kp_status(kp):
    """根据该知识点下所有错题的 last_feedback 自动更新状态

    规则：
    - 所有错题 last_feedback == "mastered" → completed
    - 有任何错题 last_feedback != "mastered"（含 null） → in_progress
    - 无关联错题 → 不改变当前状态
    """
    all_wqs = kp.wrong_questions.all()
    if not all_wqs:
        return  # 无关联错题，保持当前状态
    if all(wq.last_feedback == "mastered" for wq in all_wqs):
        if kp.status != "completed":
            kp.status = "completed"
            kp.completed_at = date.today()
    else:
        if kp.status != "in_progress":
            kp.status = "in_progress"
            kp.completed_at = None


@bp.route("/", methods=["GET"])
def list_wrong_questions():
    """获取错题列表，支持多条件筛选

    查询参数:
        kp_ids: 按知识点ID筛选（逗号分隔，如 "1,3"）
        book_name: 按书名模糊搜索
        due_only: "1" 仅显示到期待复习的
    """
    kp_ids = request.args.get("kp_ids")
    book_name = request.args.get("book_name")
    due_only = request.args.get("due_only")  # "1" 仅显示到期待复习的

    query = WrongQuestion.query

    # 多对多筛选：通过中间表 JOIN
    if kp_ids:
        id_list = [int(x) for x in kp_ids.split(",") if x.strip().isdigit()]
        if id_list:
            query = query.filter(
                WrongQuestion.id.in_(
                    db.session.query(question_kp_mapper.c.question_id).filter(
                        question_kp_mapper.c.kp_id.in_(id_list)
                    )
                )
            )

    if book_name:
        query = query.join(Book, WrongQuestion.book_id == Book.id, isouter=True).filter(
            Book.name.contains(book_name)
        )
    if due_only == "1":
        query = query.filter(WrongQuestion.next_review <= date.today())

    questions = query.order_by(WrongQuestion.next_review.asc()).all()
    return jsonify({
        "code": 0,
        "data": [q.to_dict() for q in questions],
        "total": len(questions),
    })


@bp.route("/<int:wq_id>", methods=["GET"])
def get_wrong_question(wq_id):
    """获取单个错题详情"""
    wq = WrongQuestion.query.get_or_404(wq_id)
    return jsonify({"code": 0, "data": wq.to_dict()})


@bp.route("/", methods=["POST"])
def create_wrong_question():
    """录入新错题

    请求体示例:
    {
        "book_name": "李林880题",
        "page_number": 142,
        "question_no": "综合题第3题",
        "kp_ids": [1, 3, 5]         // 关联的知识点ID列表
    }

    必填字段: book_name, page_number, question_no
    推荐字段: kp_ids —— 至少关联一个知识点
    """
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    required = ["page_number", "question_no"]
    for field in required:
        if field not in data:
            return jsonify({"code": 400, "msg": f"缺少必填字段: {field}"}), 400

    wq = WrongQuestion(
        book_id=data.get("book_id"),
        page_number=data["page_number"],
        question_no=data["question_no"],
        next_review=date.today(),  # 新错题默认今天就要复习
        created_at=date.today(),
    )

    # 【多对多】绑定知识点
    kp_ids = data.get("kp_ids", [])
    if kp_ids:
        kps = KnowledgePoint.query.filter(KnowledgePoint.id.in_(kp_ids)).all()
        wq.knowledge_points.extend(kps)

    # 【多对多】绑定错误类型
    et_ids = data.get("et_ids", [])
    if et_ids:
        ets = ErrorType.query.filter(ErrorType.id.in_(et_ids)).all()
        wq.error_types.extend(ets)

    # 【多对多】绑定技巧
    skill_ids = data.get("skill_ids", [])
    if skill_ids:
        skills = Skill.query.filter(Skill.id.in_(skill_ids)).all()
        wq.skills.extend(skills)

    db.session.add(wq)
    db.session.commit()

    # 知识点状态自动更新：新关联的 KPs → in_progress
    for kp in wq.knowledge_points:
        _sync_kp_status(kp)
    db.session.commit()

    return jsonify({"code": 0, "data": wq.to_dict(), "msg": "错题录入成功"}), 201


@bp.route("/<int:wq_id>", methods=["PUT"])
def update_wrong_question(wq_id):
    """更新错题信息

    支持更新基础字段 (book_name/page_number/question_no)
    以及知识关联 (kp_ids)，当提供 kp_ids 时会全量替换关联。
    """
    wq = WrongQuestion.query.get_or_404(wq_id)
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    # 更新基础字段
    for field in ["book_id", "page_number", "question_no"]:
        if field in data:
            setattr(wq, field, data[field])

    # 【多对多】全量替换知识点关联
    if "kp_ids" in data:
        # 记录替换前的 KPs，替换后也需要更新它们
        old_kps = list(wq.knowledge_points)
        kps = KnowledgePoint.query.filter(
            KnowledgePoint.id.in_(data["kp_ids"])
        ).all()
        wq.knowledge_points = kps  # 全量替换
    else:
        old_kps = []

    # 【多对多】全量替换错误类型关联
    if "et_ids" in data:
        ets = ErrorType.query.filter(
            ErrorType.id.in_(data["et_ids"])
        ).all()
        wq.error_types = ets  # 全量替换

    # 【多对多】全量替换技巧关联
    if "skill_ids" in data:
        skills = Skill.query.filter(
            Skill.id.in_(data["skill_ids"])
        ).all()
        wq.skills = skills  # 全量替换

    db.session.commit()

    # 知识点状态自动更新：新旧 KPs 并集都需要重算
    affected_kps = set(old_kps) | set(wq.knowledge_points)
    for kp in affected_kps:
        _sync_kp_status(kp)
    db.session.commit()

    return jsonify({"code": 0, "data": wq.to_dict(), "msg": "错题更新成功"})


@bp.route("/<int:wq_id>", methods=["DELETE"])
def delete_wrong_question(wq_id):
    """删除错题（中间表记录因 ON DELETE CASCADE 自动清除）"""
    wq = WrongQuestion.query.get_or_404(wq_id)
    # 删除前缓存关联 KPs，删除后需要重算其状态
    affected_kps = list(wq.knowledge_points)
    db.session.delete(wq)
    db.session.commit()
    # 知识点状态自动更新
    for kp in affected_kps:
        _sync_kp_status(kp)
    db.session.commit()
    return jsonify({"code": 0, "msg": "错题已删除"})


@bp.route("/<int:wq_id>/review", methods=["POST"])
def review_wrong_question(wq_id):
    """对错题进行复习反馈

    请求体: {"feedback": "mastered" | "hesitated" | "failed"}
    """
    wq = WrongQuestion.query.get_or_404(wq_id)
    data = request.get_json()
    if not data or "feedback" not in data:
        return jsonify({"code": 400, "msg": "缺少 feedback 字段"}), 400

    try:
        result = apply_review(wq, data["feedback"])
    except ValueError as e:
        return jsonify({"code": 400, "msg": str(e)}), 400

    db.session.commit()

    # 知识点状态自动更新：该错题关联的 KPs 需重算
    for kp in wq.knowledge_points:
        _sync_kp_status(kp)
    db.session.commit()

    return jsonify({"code": 0, "data": result, "msg": "复习反馈已记录"})


@bp.route("/due", methods=["GET"])
def due_questions():
    """获取今日到期待复习的错题清单"""
    questions = get_due_questions()
    return jsonify({
        "code": 0,
        "data": [q.to_dict() for q in questions],
        "total": len(questions),
    })


# -------------------- Excel 批量导入 --------------------


@bp.route("/import-template", methods=["GET"])
def download_wq_template():
    """下载错题导入模板 (.xlsx)"""
    from app.services.excel_import import generate_wq_template
    from flask import send_file
    import io

    data = generate_wq_template()
    return send_file(
        io.BytesIO(data),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="错题导入模板.xlsx",
    )


@bp.route("/import-preview", methods=["POST"])
def wq_import_preview():
    """上传错题 Excel 并返回预览数据"""
    from app.services.excel_import import parse_wq_excel

    if "file" not in request.files:
        return jsonify({"code": 400, "msg": "请上传文件"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"code": 400, "msg": "文件名为空"}), 400

    try:
        rows = parse_wq_excel(file.read())
    except Exception as e:
        return jsonify({"code": 400, "msg": f"文件解析失败: {e}"}), 400

    return jsonify({"code": 0, "data": {"total": len(rows), "rows": rows}})


@bp.route("/import-confirm", methods=["POST"])
def wq_import_confirm():
    """确认导入选中的错题行"""
    from app.models.book import Book
    from app.models.knowledge_point import KnowledgePoint
    from app.models.error_type import ErrorType

    data = request.get_json()
    if not data or "rows" not in data:
        return jsonify({"code": 400, "msg": "缺少 rows 字段"}), 400

    selected = data["rows"]
    created = 0
    errors = []

    for item in selected:
        book_name = item.get("book_name", "").strip()
        page = item.get("page_number")
        qno = item.get("question_no", "").strip()
        if not book_name or not page or not qno:
            errors.append({"row": item.get("row"), "msg": "缺少必填字段"})
            continue

        # 查找或创建书名
        book_id = None
        book = Book.query.filter_by(name=book_name).first()
        if not book:
            book = Book(name=book_name)
            db.session.add(book)
            db.session.flush()
        book_id = book.id

        wq = WrongQuestion(
            book_id=book_id,
            page_number=int(page),
            question_no=qno,
            next_review=date.today(),
            created_at=date.today(),
        )

        # 关联知识点
        kp_names = item.get("kp_names", [])
        if kp_names:
            kps = KnowledgePoint.query.filter(KnowledgePoint.name.in_(kp_names)).all()
            wq.knowledge_points.extend(kps)

        # 关联错误类型
        et_names = item.get("et_names", [])
        if et_names:
            ets = ErrorType.query.filter(ErrorType.name.in_(et_names)).all()
            wq.error_types.extend(ets)

        db.session.add(wq)
        created += 1

        # 知识点状态同步
        for kp in wq.knowledge_points:
            _sync_kp_status(kp)

    db.session.commit()
    return jsonify({
        "code": 0,
        "data": {"created": created, "errors": errors},
        "msg": f"成功导入 {created} 条错题",
    })


# -------------------- 富文本批量录入 --------------------


@bp.route("/batch", methods=["POST"])
def batch_create_wrong_questions():
    """从富文本编辑器解析结果批量创建错题

    请求体: { "questions": [{ book_id, page_number, question_no, kp_ids, skill_ids, et_ids }, ...] }
    """
    data = request.get_json()
    if not data or "questions" not in data:
        return jsonify({"code": 400, "msg": "缺少 questions 字段"}), 400

    questions = data["questions"]
    created = 0
    errors = []

    for idx, item in enumerate(questions):
        book_id = item.get("book_id")
        page_number = item.get("page_number")
        question_no = item.get("question_no", "").strip()

        if not question_no:
            errors.append({"index": idx, "msg": "question_no 为空"})
            continue

        wq = WrongQuestion(
            book_id=book_id,
            page_number=page_number or 0,
            question_no=question_no,
            next_review=date.today(),
            created_at=date.today(),
        )

        # 关联知识点
        kp_ids = item.get("kp_ids", [])
        if kp_ids:
            kps = KnowledgePoint.query.filter(KnowledgePoint.id.in_(kp_ids)).all()
            wq.knowledge_points.extend(kps)

        # 关联技巧
        skill_ids = item.get("skill_ids", [])
        if skill_ids:
            skills_list = Skill.query.filter(Skill.id.in_(skill_ids)).all()
            wq.skills.extend(skills_list)

        # 关联错误类型
        et_ids = item.get("et_ids", [])
        if et_ids:
            ets = ErrorType.query.filter(ErrorType.id.in_(et_ids)).all()
            wq.error_types.extend(ets)

        db.session.add(wq)
        created += 1

        # 知识点状态同步
        for kp in wq.knowledge_points:
            _sync_kp_status(kp)

    db.session.commit()
    return jsonify({
        "code": 0,
        "data": {"created": created, "errors": errors},
        "msg": f"成功创建 {created} 条错题",
    })

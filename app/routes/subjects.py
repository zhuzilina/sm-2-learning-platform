"""科目 API 路由"""
from flask import Blueprint, jsonify, request

from app import db
from app.models.subject import Subject
from app.models.knowledge_point import KnowledgePoint
from app.models.wrong_question import WrongQuestion, question_kp_mapper


bp = Blueprint("subjects", __name__)


@bp.route("/", methods=["GET"])
def list_subjects():
    """获取科目列表"""
    subjects = Subject.query.order_by(Subject.name).all()
    return jsonify({
        "code": 0,
        "data": [s.to_dict() for s in subjects],
        "total": len(subjects),
    })


@bp.route("/<int:subject_id>", methods=["GET"])
def get_subject(subject_id):
    """获取单个科目详情"""
    subject = Subject.query.get_or_404(subject_id)
    return jsonify({"code": 0, "data": subject.to_dict()})


@bp.route("/", methods=["POST"])
def create_subject():
    """创建科目（可指定目标分）"""
    data = request.get_json()
    if not data or "name" not in data:
        return jsonify({"code": 400, "msg": "缺少必填字段: name"}), 400

    # 检查重名
    if Subject.query.filter_by(name=data["name"]).first():
        return jsonify({"code": 400, "msg": f"科目「{data['name']}」已存在"}), 400

    subject = Subject(
        name=data["name"],
        target_score=data.get("target_score", 0),
    )
    db.session.add(subject)
    db.session.commit()

    return jsonify({"code": 0, "data": subject.to_dict(), "msg": "科目创建成功"}), 201


@bp.route("/<int:subject_id>", methods=["PUT"])
def update_subject(subject_id):
    """更新科目名称/目标分"""
    subject = Subject.query.get_or_404(subject_id)
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    if "name" in data:
        existing = Subject.query.filter_by(name=data["name"]).first()
        if existing and existing.id != subject_id:
            return jsonify({"code": 400, "msg": f"科目「{data['name']}」已存在"}), 400
        subject.name = data["name"]

    if "target_score" in data:
        subject.target_score = data["target_score"]

    db.session.commit()
    return jsonify({"code": 0, "data": subject.to_dict(), "msg": "科目更新成功"})


@bp.route("/<int:subject_id>", methods=["DELETE"])
def delete_subject(subject_id):
    """删除科目（级联删除下属模块，知识点 subject_id 设为 NULL）"""
    subject = Subject.query.get_or_404(subject_id)
    db.session.delete(subject)
    db.session.commit()
    return jsonify({"code": 0, "msg": "科目已删除"})


# -------------------- 分数进度计算 --------------------


def _calc_subject_score_progress(subject_id):
    """计算一个科目的分数进度

    每个知识点的分数贡献 =
        target_score × (effective_weight / Σ effective_weight) × mastery

    其中:
      - effective_weight = weight × (1 + question_proportion)
      - question_proportion = 该知识点错题数 / 该科目下全部门知识点错题数
      - mastery = mastered_count / max(total_count, 1)
    """
    subject = Subject.query.get(subject_id)
    if not subject or not subject.target_score:
        return {
            "subject_id": subject_id,
            "subject_name": subject.name if subject else "",
            "target_score": 0,
            "earned_score": 0,
            "progress_percentage": 0,
            "kp_details": [],
        }

    target_score = subject.target_score
    kps = KnowledgePoint.query.filter_by(subject_id=subject_id).all()

    # 先统计该科目下所有知识点的总错题数
    total_wq_count = 0
    kp_stats = []
    for kp in kps:
        cnt = kp.wrong_questions.count()
        total_wq_count += cnt
        kp_stats.append({"kp": kp, "wq_count": cnt})

    if total_wq_count == 0:
        return {
            "subject_id": subject_id,
            "subject_name": subject.name,
            "target_score": target_score,
            "earned_score": 0,
            "progress_percentage": 0,
            "kp_details": [],
        }

    # 第一遍：计算 effective_weight
    kp_data = []
    total_effective_weight = 0
    for ks in kp_stats:
        kp = ks["kp"]
        wq_count = ks["wq_count"]
        if wq_count == 0:
            continue

        # mastery = 已掌握错题 / 总错题
        mastered_count = WrongQuestion.query.filter(
            WrongQuestion.id.in_(
                db.session.query(question_kp_mapper.c.question_id).filter(
                    question_kp_mapper.c.kp_id == kp.id
                )
            ),
            WrongQuestion.last_feedback == "mastered",
        ).count()
        mastery = mastered_count / wq_count

        question_proportion = wq_count / total_wq_count
        effective_weight = kp.weight * (1 + question_proportion)
        total_effective_weight += effective_weight

        kp_data.append({
            "kp_id": kp.id,
            "kp_name": kp.name,
            "weight": kp.weight,
            "wq_count": wq_count,
            "mastered_count": mastered_count,
            "mastery": round(mastery, 4),
            "question_proportion": round(question_proportion, 4),
            "effective_weight": round(effective_weight, 4),
        })

    # 第二遍：计算分数
    earned_score = 0
    for kd in kp_data:
        score_share = target_score * (kd["effective_weight"] / total_effective_weight)
        kd["score_share"] = round(score_share, 1)
        kd["earned"] = round(score_share * kd["mastery"], 1)
        earned_score += kd["earned"]

    return {
        "subject_id": subject_id,
        "subject_name": subject.name,
        "target_score": target_score,
        "earned_score": round(earned_score, 1),
        "progress_percentage": round(earned_score / target_score * 100, 1) if target_score > 0 else 0,
        "kp_details": kp_data,
    }


@bp.route("/score-progress", methods=["GET"])
def all_score_progress():
    """获取全科目分数进度汇总"""
    subjects = Subject.query.order_by(Subject.name).all()
    results = []
    total_target = 0
    total_earned = 0
    for s in subjects:
        sp = _calc_subject_score_progress(s.id)
        results.append(sp)
        total_target += sp["target_score"]
        total_earned += sp["earned_score"]

    return jsonify({
        "code": 0,
        "data": {
            "subjects": results,
            "total_target": total_target,
            "total_earned": round(total_earned, 1),
            "overall_progress": round(total_earned / total_target * 100, 1) if total_target > 0 else 0,
        },
    })


@bp.route("/<int:subject_id>/score-progress", methods=["GET"])
def subject_score_progress(subject_id):
    """获取单个科目的分数进度详情"""
    sp = _calc_subject_score_progress(subject_id)
    return jsonify({"code": 0, "data": sp})

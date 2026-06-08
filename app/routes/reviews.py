"""复习与周度总结 API 路由

【知识点重构 v3.0】
- is_completed → status 字段
- subject/module 字符串 → Subject/Module 表关联
"""
from datetime import date, timedelta
from collections import Counter

from flask import Blueprint, jsonify, request

from app import db
from app.models import KnowledgePoint, Subject, Module
from app.models.wrong_question import WrongQuestion
from app.models.daily_log import DailyLog
from app.services.sm2 import get_due_questions
from app.routes.subjects import _calc_subject_score_progress

bp = Blueprint("reviews", __name__)


@bp.route("/daily-tasks", methods=["GET"])
def get_daily_tasks():
    """生成《今日作战清单》

    包含：
      1. 今日到期待复习的错题列表
      2. 今日建议攻克的知识点（从周计划中尚未完成的）
    """
    # 待复习错题
    due_questions = get_due_questions()

    # 今日建议知识点（未完成的前5个）
    today_kps = KnowledgePoint.query.filter(
        KnowledgePoint.status != "completed"
    ).order_by(Subject.name, Module.name).join(
        Subject, KnowledgePoint.subject_id == Subject.id, isouter=True
    ).join(
        Module, KnowledgePoint.module_id == Module.id, isouter=True
    ).limit(5).all()

    # 遍历每道题关联的所有知识点
    kp_names = set()
    kp_counter = Counter()
    for q in due_questions:
        for kp in q.knowledge_points:
            kp_names.add(kp.name)
            kp_counter[kp.name] += 1

    # 生成"高频盲区"标签
    hot_kps = [{"name": name, "count": cnt}
               for name, cnt in kp_counter.most_common(5)]

    # ---- 分数进度 ----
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

    return jsonify({
        "code": 0,
        "data": {
            "date": date.today().isoformat(),
            "due_review_count": len(due_questions),
            "due_questions": [q.to_dict() for q in due_questions],
            "today_knowledge_points": [kp.to_dict() for kp in today_kps],
            "target_kps": list(kp_names),
            "hot_kps": hot_kps,
            "score_progress": {
                "subjects": subject_scores,
                "total_target": total_target,
                "total_earned": round(total_earned, 1),
                "overall_progress": round(total_earned / total_target * 100, 1) if total_target > 0 else 0,
            },
        },
        "msg": f"今日需复习 {len(due_questions)} 道错题，攻克 {len(today_kps)} 个新知识点",
    })


@bp.route("/weekly-summary", methods=["GET"])
def get_weekly_summary():
    """生成周度学习总结数据（供 LLM 分析使用）

    默认取最近 7 天数据。
    """
    end_date = date.today()
    start_date = end_date - timedelta(days=6)

    # 本周错题复习统计
    weekly_reviews = WrongQuestion.query.filter(
        WrongQuestion.next_review.between(start_date, end_date)
    ).all()

    # 本周日志
    weekly_logs = DailyLog.query.filter(
        DailyLog.date.between(start_date, end_date)
    ).order_by(DailyLog.date.asc()).all()

    # 本周新增知识点（status 变为 completed 且 completed_at 在本周内）
    weekly_completed_kps = KnowledgePoint.query.filter(
        KnowledgePoint.completed_at.between(start_date, end_date)
    ).all()

    # 总进度
    total_weight = db.session.query(
        db.func.coalesce(db.func.sum(KnowledgePoint.weight), 0)
    ).scalar()
    completed_weight = db.session.query(
        db.func.coalesce(db.func.sum(KnowledgePoint.weight), 0)
    ).filter(KnowledgePoint.status == "completed").scalar()

    # 本周错误最多的书籍排序
    book_counter = Counter()
    for q in weekly_reviews:
        book_name = q.book.name if q.book else "未知"
        book_counter[book_name] += 1

    error_books = [
        {
            "book": book,
            "error_count": count,
            "detail": f"《{book}》共出现{count}次错误/复习"
        }
        for book, count in book_counter.most_common(10)
    ]

    # 高频共现知识点分析
    kp_counter = Counter()
    co_occurrence = Counter()

    for q in weekly_reviews:
        kps = list(q.knowledge_points)
        for kp in kps:
            kp_counter[kp.name] += 1
        # 统计共现对：同一道题上的知识点两两组合
        if len(kps) >= 2:
            names = sorted([kp.name for kp in kps])
            for i in range(len(names)):
                for j in range(i + 1, len(names)):
                    co_occurrence[(names[i], names[j])] += 1

    hot_kps = [
        {"name": name, "count": cnt}
        for name, cnt in kp_counter.most_common(10)
    ]
    top_co_occur = [
        {"kp_a": pair[0], "kp_b": pair[1], "count": cnt}
        for pair, cnt in co_occurrence.most_common(10)
    ]

    progress_pct = round((completed_weight / total_weight * 100), 1) if total_weight > 0 else 0

    summary = {
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
        },
        "metrics": {
            "reviewed_count": len(weekly_reviews),
            "new_knowledge_points": len(weekly_completed_kps),
            "total_knowledge_points": KnowledgePoint.query.count(),
            "completed_knowledge_points": KnowledgePoint.query.filter(
                KnowledgePoint.status == "completed"
            ).count(),
            "progress_percentage": progress_pct,
        },
        "error_books": error_books,
        "hot_kps": hot_kps,
        "top_co_occur": top_co_occur,
        "daily_logs": [log.to_dict() for log in weekly_logs],
    }

    # LLM Prompt 数据拼装
    llm_prompt_data = {
        "metrics": {
            "新增错题数": sum(
                log.added_errors_count for log in weekly_logs
            ),
            "复习题数": len(weekly_reviews),
            "攻克知识点": len(weekly_completed_kps),
        },
        "error_books": [
            f"《{b['book']}》" for b in error_books[:5]
        ],
        "hot_knowledge_points": hot_kps[:8],
        "top_co_occurrence_pairs": top_co_occur[:5],
        "daily_logs": [
            {
                "date": log.date.strftime("%m-%d"),
                "focus": log.focus_level,
                "fatigue": log.fatigue_level,
                "note": log.daily_note,
            }
            for log in weekly_logs
        ],
    }

    return jsonify({
        "code": 0,
        "data": {
            "summary": summary,
            "llm_prompt_data": llm_prompt_data,
        },
    })

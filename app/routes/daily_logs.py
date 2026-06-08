"""综合状态日志 API 路由"""
from datetime import date

from flask import Blueprint, jsonify, request

from app import db
from app.models.daily_log import DailyLog

bp = Blueprint("daily_logs", __name__)


@bp.route("/", methods=["GET"])
def list_daily_logs():
    """获取日志列表，支持日期范围筛选"""
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    limit = request.args.get("limit", 31, type=int)

    query = DailyLog.query
    if start_date:
        query = query.filter(DailyLog.date >= start_date)
    if end_date:
        query = query.filter(DailyLog.date <= end_date)

    logs = query.order_by(DailyLog.date.desc()).limit(limit).all()
    return jsonify({
        "code": 0,
        "data": [log.to_dict() for log in logs],
        "total": len(logs),
    })


@bp.route("/<string:log_date>", methods=["GET"])
def get_daily_log(log_date):
    """获取指定日期的日志"""
    try:
        d = date.fromisoformat(log_date)
    except ValueError:
        return jsonify({"code": 400, "msg": "日期格式无效，请使用 YYYY-MM-DD"}), 400

    log = DailyLog.query.get(d)
    if not log:
        return jsonify({"code": 404, "msg": "当日无日志记录"}), 404
    return jsonify({"code": 0, "data": log.to_dict()})


@bp.route("/", methods=["POST"])
def create_daily_log():
    """创建或更新当日日志（UPSERT）

    请求体示例:
    {
        "date": "2026-06-07",
        "focus_level": 4,
        "fatigue_level": 2,
        "daily_note": "线性代数特征值部分卡壳",
        "added_errors_count": 3,
        "reviewed_count": 15
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    required = ["focus_level", "fatigue_level"]
    for field in required:
        if field not in data:
            return jsonify({"code": 400, "msg": f"缺少必填字段: {field}"}), 400

    log_date = data.get("date", date.today().isoformat())
    try:
        d = date.fromisoformat(log_date)
    except (ValueError, TypeError):
        return jsonify({"code": 400, "msg": "日期格式无效，请使用 YYYY-MM-DD"}), 400

    # UPSERT: 当日已有记录则更新，否则创建
    log = DailyLog.query.get(d)
    if log:
        log.focus_level = data.get("focus_level", log.focus_level)
        log.fatigue_level = data.get("fatigue_level", log.fatigue_level)
        log.daily_note = data.get("daily_note", log.daily_note)
        log.added_errors_count = data.get("added_errors_count", log.added_errors_count)
        log.reviewed_count = data.get("reviewed_count", log.reviewed_count)
        msg = "日志已更新"
    else:
        log = DailyLog(
            date=d,
            focus_level=data["focus_level"],
            fatigue_level=data["fatigue_level"],
            daily_note=data.get("daily_note"),
            added_errors_count=data.get("added_errors_count", 0),
            reviewed_count=data.get("reviewed_count", 0),
        )
        db.session.add(log)
        msg = "日志创建成功"

    db.session.commit()
    return jsonify({"code": 0, "data": log.to_dict(), "msg": msg}), (201 if not log else 200)

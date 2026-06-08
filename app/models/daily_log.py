"""数据模型 — 综合状态日志表 (daily_logs)"""
from app import db


class DailyLog(db.Model):
    """综合状态日志表
    用于在每日晚间录入错题时，顺带采集用户当天的综合主客观数据，
    作为后续 LLM 自动做"周度总结和问题诊断"的语料来源。
    """
    __tablename__ = "daily_logs"

    date = db.Column(db.Date, primary_key=True, comment="日期主键 (YYYY-MM-DD)")
    focus_level = db.Column(db.Integer, nullable=False, comment="主观专注度评分（1-5星）")
    fatigue_level = db.Column(db.Integer, nullable=False, comment="主观疲劳度评分（1-5星）")
    daily_note = db.Column(db.Text, nullable=True, comment="极简晚间日记：一句心得或卡壳记录")
    added_errors_count = db.Column(db.Integer, default=0, comment="当日录入的新增错题数(系统统计)")
    reviewed_count = db.Column(db.Integer, default=0, comment="当日完成的复习题数(系统统计)")

    def to_dict(self):
        return {
            "date": self.date.isoformat(),
            "focus_level": self.focus_level,
            "fatigue_level": self.fatigue_level,
            "daily_note": self.daily_note,
            "added_errors_count": self.added_errors_count,
            "reviewed_count": self.reviewed_count,
        }

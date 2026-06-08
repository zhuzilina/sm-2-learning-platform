"""数据模型 — 错题索引表 (wrong_questions) & 多对多中间表

【多对多重构 v2.0】
移除了 kp_id 外键，引入 question_kp_mapper 中间表，
一道错题可关联多个知识点，一个知识点可被多道错题引用。

【书名独立管理】
book_name 自由文本 → book_id 外键引用 books 表。
"""
from datetime import date, timedelta

from app import db


# -------------------- 多对多中间表 --------------------

question_kp_mapper = db.Table(
    "question_kp_mapper",
    db.Column(
        "question_id",
        db.Integer,
        db.ForeignKey("wrong_questions.id", ondelete="CASCADE"),
        primary_key=True,
        comment="错题ID",
    ),
    db.Column(
        "kp_id",
        db.Integer,
        db.ForeignKey("knowledge_points.id", ondelete="CASCADE"),
        primary_key=True,
        comment="知识点ID",
    ),
    extend_existing=True,  # 安全重载
)

question_et_mapper = db.Table(
    "question_et_mapper",
    db.Column(
        "question_id",
        db.Integer,
        db.ForeignKey("wrong_questions.id", ondelete="CASCADE"),
        primary_key=True,
        comment="错题ID",
    ),
    db.Column(
        "et_id",
        db.Integer,
        db.ForeignKey("error_types.id", ondelete="CASCADE"),
        primary_key=True,
        comment="错误类型ID",
    ),
    extend_existing=True,
)

question_skill_mapper = db.Table(
    "question_skill_mapper",
    db.Column(
        "question_id",
        db.Integer,
        db.ForeignKey("wrong_questions.id", ondelete="CASCADE"),
        primary_key=True,
        comment="错题ID",
    ),
    db.Column(
        "skill_id",
        db.Integer,
        db.ForeignKey("skills.id", ondelete="CASCADE"),
        primary_key=True,
        comment="技巧ID",
    ),
    extend_existing=True,
)


# -------------------- 错题索引表 --------------------

class WrongQuestion(db.Model):
    """错题索引表
    SM-2 引擎的核心数据表。仅存错题的物理定位属性（书名/页码/题号），
    绝不存储 content 或 image_url 等非结构化字段。
    通过多对多中间表关联到知识点。
    通过 book_id 外键关联到书名表。
    """
    __tablename__ = "wrong_questions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id", ondelete="SET NULL"), nullable=True, comment="书名ID")
    page_number = db.Column(db.Integer, nullable=False, comment="物理定位：页码")
    question_no = db.Column(db.String(64), nullable=False, comment="物理定位：题号")
    error_count = db.Column(db.Integer, default=1, comment="该题目历史累计错误的总次数")

    # 书名关系
    book = db.relationship("Book", backref=db.backref("wrong_questions", lazy="dynamic"))

    # SM-2 算法字段
    sm2_ef = db.Column(db.Float, default=2.5, comment="简易度因子 (Easiness Factor)")
    sm2_n = db.Column(db.Integer, default=1, comment="连续复习正确次数阶段")
    sm2_interval = db.Column(db.Integer, default=1, comment="下一次复习的日期间隔（天数）")
    next_review = db.Column(db.Date, nullable=False, comment="下次需要提取复习的目标日期")
    created_at = db.Column(db.Date, nullable=False, comment="首次录入时间")
    last_feedback = db.Column(db.String(20), nullable=True, comment="最近一次复习反馈: mastered/hesitated/failed")

    # 【核心重构】多对多关系：一道错题 ↔ 多个知识点
    knowledge_points = db.relationship(
        "KnowledgePoint",
        secondary=question_kp_mapper,
        lazy="subquery",
        backref=db.backref("wrong_questions", lazy="dynamic"),
    )

    # 多对多关系：一道错题 ↔ 多个错误类型
    error_types = db.relationship(
        "ErrorType",
        secondary=question_et_mapper,
        lazy="subquery",
        backref=db.backref("wrong_questions", lazy="dynamic"),
    )

    # 多对多关系：一道错题 ↔ 多个技巧
    skills = db.relationship(
        "Skill",
        secondary=question_skill_mapper,
        lazy="subquery",
        backref=db.backref("wrong_questions", lazy="dynamic"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "kp_ids": [kp.id for kp in self.knowledge_points],
            "kp_names": [kp.name for kp in self.knowledge_points],
            "et_ids": [et.id for et in self.error_types],
            "et_names": [et.name for et in self.error_types],
            "skill_ids": [s.id for s in self.skills],
            "skill_names": [s.name for s in self.skills],
            "book_id": self.book_id,
            "book_name": self.book.name if self.book else None,
            "page_number": self.page_number,
            "question_no": self.question_no,
            "error_count": self.error_count,
            "ef": round(self.sm2_ef, 2),
            "n": self.sm2_n,
            "interval": self.sm2_interval,
            "next_review": self.next_review.isoformat(),
            "created_at": self.created_at.isoformat(),
            "last_feedback": self.last_feedback,
        }

"""数据模型 — 知识点表 (knowledge_points)"""
from datetime import date

from app import db


class KnowledgePoint(db.Model):
    """知识点表
    存储整个考研大纲拆解后的量化指标，每一项是一个原子考点。
    通过多对多中间表关联到错题。

    字段变更 v3.0:
    - subject (str) → subject_id (FK)
    - module (str) → module_id (FK)
    - is_completed (bool) → status (str: not_started/in_progress/completed)
    """
    __tablename__ = "knowledge_points"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.id", ondelete="SET NULL"),
        nullable=True,
        comment="科目ID",
    )
    module_id = db.Column(
        db.Integer,
        db.ForeignKey("modules.id", ondelete="SET NULL"),
        nullable=True,
        comment="模块ID",
    )
    name = db.Column(db.String(128), nullable=False, comment="考点名称（如：矩阵的特征值与特征向量）")
    weight = db.Column(db.Integer, default=1, comment="考点权重/分值估算（用于计算总体进度）")
    status = db.Column(
        db.String(20),
        default="not_started",
        comment="学习状态: not_started(待开始) / in_progress(进行中) / completed(已完成)",
    )
    completed_at = db.Column(db.Date, nullable=True, comment="完成日期 (YYYY-MM-DD)")

    # 关系
    subject = db.relationship("Subject", backref=db.backref("knowledge_points", lazy="dynamic"))
    module = db.relationship("Module", backref=db.backref("knowledge_points", lazy="dynamic"))

    # 【重构】多对多关系在 WrongQuestion 中通过 backref 声明，
    # 因此这里无需重复定义 wrong_questions 字段。
    # 可通过 kp.wrong_questions 访问关联的错题（lazy="dynamic"）。

    def to_dict(self):
        return {
            "id": self.id,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else None,
            "module_id": self.module_id,
            "module_name": self.module.name if self.module else None,
            "name": self.name,
            "weight": self.weight,
            "status": self.status,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    def mark_completed(self):
        """标记为已完成"""
        self.status = "completed"
        self.completed_at = date.today()

    def related_question_count(self) -> int:
        """获取关联到此知识点的错题数量"""
        return self.wrong_questions.count()

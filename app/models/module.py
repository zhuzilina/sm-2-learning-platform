"""数据模型 — 模块表 (modules)"""
from datetime import date

from app import db


class Module(db.Model):
    """模块表
    属于某个科目的子模块，如"高等数学"下的"极限"、"导数"等。
    通过 subject_id 关联科目，级联删除。知识点引用时 SET NULL。
    """
    __tablename__ = "modules"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment="模块名称")
    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属科目ID",
    )
    created_at = db.Column(db.Date, default=date.today, comment="创建日期")

    subject = db.relationship("Subject", backref=db.backref("modules", lazy="dynamic"))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

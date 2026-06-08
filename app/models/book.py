"""数据模型 — 书名表 (books)

【v2.0】新增 subject_id 外键，书名可关联到科目。
选中书后，知识点联想自动按科目范围过滤。
"""
from datetime import date

from app import db


class Book(db.Model):
    """书名表
    独立管理的书名实体，如"李林880题"、"汤家凤1800题"等。
    一对多关联错题 (WrongQuestion)，删除时错题的 book_id 置为 NULL。
    可选关联科目，用于知识点搜索范围约束。
    """
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(128), nullable=False, unique=True, comment="书名")
    subject_id = db.Column(
        db.Integer, db.ForeignKey("subjects.id", ondelete="SET NULL"),
        nullable=True, comment="关联科目ID",
    )
    created_at = db.Column(db.Date, default=date.today, comment="创建日期")

    subject = db.relationship("Subject", backref=db.backref("books", lazy="dynamic"))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

"""数据模型 — 错误类型表"""
from datetime import date

from app import db


class ErrorType(db.Model):
    """错误类型
    一道错题可对应多个错误类型（多对多）。
    """
    __tablename__ = "error_types"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(128), nullable=False, unique=True, comment="错误类型")
    created_at = db.Column(db.Date, default=date.today, comment="创建日期")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

"""数据模型 — 科目表 (subjects)"""
from datetime import date

from app import db


class Subject(db.Model):
    """科目表
    独立管理的科目实体，如"高等数学"、"线性代数"、"408综合"等。
    一对多关联模块 (Module)，级联删除。
    """
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, unique=True, comment="科目名称")
    target_score = db.Column(db.Integer, default=0, comment="目标分数（用于分数进度计算）")
    created_at = db.Column(db.Date, default=date.today, comment="创建日期")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "target_score": self.target_score or 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

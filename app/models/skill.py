"""数据模型 — 技巧表 (skills)

【新增 v1.0】
与错误的关联方式: 通过 question_skill_mapper 多对多中间表，
一道错题可关联多个技巧，一个技巧可被多道错题引用。
"""
from datetime import date
from app import db


class Skill(db.Model):
    """技巧表
    记录解题技巧、方法等，通过多对多关联到错题。
    """
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(128), nullable=False, unique=True, comment="技巧")
    created_at = db.Column(db.Date, default=date.today, comment="创建日期")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

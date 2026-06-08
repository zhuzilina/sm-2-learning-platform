"""数据模型包初始化"""
from app.models.knowledge_point import KnowledgePoint  # noqa
from app.models.wrong_question import WrongQuestion, question_kp_mapper, question_et_mapper, question_skill_mapper  # noqa
from app.models.daily_log import DailyLog  # noqa
from app.models.subject import Subject  # noqa
from app.models.module import Module  # noqa
from app.models.book import Book  # noqa
from app.models.error_type import ErrorType  # noqa
from app.models.skill import Skill  # noqa

"""系统配置模块"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


class Config:
    """基础配置"""
    SECRET_KEY = os.environ.get("SECRET_KEY", "sm2-study-platform-dev-key")

    # SQLite 数据库路径
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'study.db')}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

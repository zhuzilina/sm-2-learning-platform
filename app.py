"""考研错题复习与知识点学习自动化系统 — 入口文件"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

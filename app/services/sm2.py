"""SM-2 算法核心逻辑

实现了改进版 SM-2 算法，将原版 0-5 评分压缩为三态映射：
  - 秒杀 (完全掌握)  → q = 5
  - 磕绊 (看答案才懂) → q = 3
  - 又错 (毫无头绪)   → q = 1
"""
from datetime import date, timedelta
import math

from app.models.wrong_question import WrongQuestion


# -------------------- 纯函数：SM-2 数学公式 --------------------

def update_ef(current_ef: float, quality: int) -> float:
    """更新简易度因子 EF (Easiness Factor)

    公式: EF_new = EF_old + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    约束: EF_new 不低于 1.3
    """
    delta = 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)
    new_ef = current_ef + delta
    return max(new_ef, 1.3)


def compute_next_interval(
    current_n: int,
    current_interval: int,
    ef: float,
    quality: int,
) -> tuple[int, int, float]:
    """计算下一次复习参数

    返回: (new_n, new_interval, new_ef)

    规则:
      - q < 3: 重置 n=1, interval=1, error_count+1
      - q >= 3:
          n=1 → interval=1
          n=2 → interval=6
          n>2 → interval=ceil(I(n-1) * EF)
          连续正确次数 n += 1
    """
    new_ef = update_ef(ef, quality)

    if quality < 3:
        # 未通过：重置
        return (1, 1, new_ef)

    # 通过：计算新间隔
    new_n = current_n + 1
    if new_n == 1:
        new_interval = 1
    elif new_n == 2:
        new_interval = 6
    else:
        new_interval = math.ceil(current_interval * new_ef)

    return (new_n, new_interval, new_ef)


# -------------------- 质量评分映射 --------------------

QUALITY_MAP = {
    "mastered": 5,    # 秒杀
    "hesitated": 3,   # 磕绊
    "failed": 1,      # 又错
}


# -------------------- 业务操作 --------------------

def apply_review(question: WrongQuestion, feedback: str) -> dict:
    """对一道错题应用复习反馈，更新 SM-2 参数

    Args:
        question: WrongQuestion 模型实例
        feedback: 反馈字符串，接受 "mastered" / "hesitated" / "failed"

    Returns:
        dict: 更新后的参数字典（含变更摘要）
    """
    quality = QUALITY_MAP.get(feedback)
    if quality is None:
        raise ValueError(f"无效的反馈值: {feedback}，可选: mastered / hesitated / failed")

    new_n, new_interval, new_ef = compute_next_interval(
        current_n=question.sm2_n,
        current_interval=question.sm2_interval,
        ef=question.sm2_ef,
        quality=quality,
    )

    old_n = question.sm2_n
    old_interval = question.sm2_interval
    old_ef = round(question.sm2_ef, 2)

    # 更新字段
    question.sm2_n = new_n
    question.sm2_interval = new_interval
    question.sm2_ef = new_ef
    question.next_review = date.today() + timedelta(days=new_interval)

    if quality < 3:
        question.error_count += 1

    # 记录最近一次复习反馈（用于知识点状态自动更新）
    question.last_feedback = feedback

    return {
        "question_id": question.id,
        "feedback": feedback,
        "quality": quality,
        "changes": {
            "sm2_n": {"old": old_n, "new": new_n},
            "sm2_interval": {"old": old_interval, "new": new_interval},
            "sm2_ef": {"old": old_ef, "new": round(new_ef, 2)},
            "error_count": question.error_count,
        },
        "next_review": question.next_review.isoformat(),
    }


# -------------------- 定时任务辅助 --------------------

def get_due_questions() -> list[WrongQuestion]:
    """获取今日到期待复习的错题列表（next_review <= today）"""
    from app import db

    return WrongQuestion.query.filter(
        WrongQuestion.next_review <= date.today()
    ).order_by(WrongQuestion.next_review.asc()).all()

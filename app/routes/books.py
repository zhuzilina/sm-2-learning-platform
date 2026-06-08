"""书名 API 路由"""
from flask import Blueprint, jsonify, request

from app import db
from app.models.book import Book
from app.models.wrong_question import WrongQuestion

bp = Blueprint("books", __name__)


@bp.route("/", methods=["GET"])
def list_books():
    """获取书名列表"""
    books = Book.query.order_by(Book.name).all()
    return jsonify({
        "code": 0,
        "data": [b.to_dict() for b in books],
        "total": len(books),
    })


@bp.route("/<int:book_id>", methods=["GET"])
def get_book(book_id):
    """获取单本书籍"""
    book = Book.query.get_or_404(book_id)
    return jsonify({"code": 0, "data": book.to_dict()})


@bp.route("/", methods=["POST"])
def create_book():
    """创建书名"""
    data = request.get_json()
    if not data or "name" not in data:
        return jsonify({"code": 400, "msg": "缺少必填字段: name"}), 400

    if Book.query.filter_by(name=data["name"]).first():
        return jsonify({"code": 400, "msg": f"书名「{data['name']}」已存在"}), 400

    book = Book(name=data["name"], subject_id=data.get("subject_id"))
    db.session.add(book)
    db.session.commit()

    return jsonify({"code": 0, "data": book.to_dict(), "msg": "书名创建成功"}), 201


@bp.route("/<int:book_id>", methods=["PUT"])
def update_book(book_id):
    """更新书名"""
    book = Book.query.get_or_404(book_id)
    data = request.get_json()
    if not data:
        return jsonify({"code": 400, "msg": "请求体不能为空"}), 400

    if "name" in data:
        existing = Book.query.filter_by(name=data["name"]).first()
        if existing and existing.id != book_id:
            return jsonify({"code": 400, "msg": f"书名「{data['name']}」已存在"}), 400
        book.name = data["name"]

    if "subject_id" in data:
        book.subject_id = data["subject_id"]

    db.session.commit()

    return jsonify({"code": 0, "data": book.to_dict(), "msg": "书名更新成功"})


@bp.route("/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    """删除书名（关联错题的 book_id 置为 NULL）"""
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    return jsonify({"code": 0, "msg": "书名已删除"})


@bp.route("/search", methods=["GET"])
def search_books():
    """搜索书名（用于 Mention 联想）

    查询参数 q 为空时返回使用次数最多的前 10 本书。
    """
    from sqlalchemy import func as sa_func

    q = request.args.get("q", "").strip()

    query = db.session.query(
        Book.id,
        Book.name,
        sa_func.count(WrongQuestion.id).label("usage_count"),
    ).outerjoin(
        WrongQuestion,
        Book.id == WrongQuestion.book_id,
    ).group_by(Book.id)

    if q:
        query = query.filter(Book.name.contains(q))

    rows = query.order_by(sa_func.count(WrongQuestion.id).desc()).limit(10).all()

    # 查 subject_id
    book_map = {b.id: b for b in Book.query.filter(Book.id.in_([r.id for r in rows])).all()} if rows else {}

    return jsonify({
        "code": 0,
        "data": [{
            "id": r.id,
            "name": r.name,
            "subject_id": book_map[r.id].subject_id if r.id in book_map else None,
        } for r in rows],
    })

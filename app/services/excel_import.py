"""Excel 导入导出工具函数"""
import io
from datetime import date

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# ---- 样式 ----
HEADER_FONT = Font(name="Microsoft YaHei", bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
CELL_ALIGN = Alignment(vertical="center", wrap_text=True)
THIN_BORDER = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)
NOTE_FONT = Font(name="Microsoft YaHei", size=10, color="888888", italic=True)


def _style_header(ws, cols):
    """给表头行加样式"""
    for col_idx, _ in enumerate(cols, 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        cell.border = THIN_BORDER


def _style_cells(ws, row_count, col_count):
    """给数据区域加样式"""
    for row in range(2, row_count + 2):
        for col in range(1, col_count + 1):
            cell = ws.cell(row=row, column=col)
            cell.alignment = CELL_ALIGN
            cell.border = THIN_BORDER


# -------------------- 知识点模板 --------------------

KP_TEMPLATE_COLS = ["科目名称", "模块名称", "知识点名称", "权重"]
KP_TEMPLATE_NOTES = [
    "必填，如：高等数学",
    "可选，如：极限",
    "必填，如：等价无穷小代换",
    "可选，默认 1，如：3",
]


def generate_kp_template() -> bytes:
    """生成知识点导入模板 (.xlsx)"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "知识点导入模板"

    # 表头
    ws.append(KP_TEMPLATE_COLS)
    _style_header(ws, KP_TEMPLATE_COLS)

    # 示例行
    ws.append(["高等数学", "极限", "等价无穷小代换", 3])
    ws.append(["线性代数", "矩阵", "矩阵乘法", 2])

    # 列宽
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 28
    ws.column_dimensions["D"].width = 10

    # 说明行
    ws.append([])
    note_row = 5
    for idx, note in enumerate(KP_TEMPLATE_NOTES, 1):
        cell = ws.cell(row=note_row, column=idx, value=note)
        cell.font = NOTE_FONT

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def parse_kp_excel(file_bytes: bytes) -> list[dict]:
    """解析知识点 Excel，返回行列表"""
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes))
    ws = wb.active
    rows = []
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        vals = [v.strip() if isinstance(v, str) else v for v in row]
        name = vals[2] if len(vals) > 2 else None
        if not name or not str(name).strip():
            continue
        name_str = str(name).strip()

        # 跳过说明行（以"必填"、"可选"开头）
        if name_str.startswith("必填") or name_str.startswith("可选"):
            continue

        weight = 1
        if len(vals) > 3 and vals[3] is not None:
            try:
                weight = int(vals[3])
            except (ValueError, TypeError):
                weight = 1

        rows.append({
            "row": row_idx - 1,
            "subject_name": str(vals[0]).strip() if vals[0] else "",
            "module_name": str(vals[1]).strip() if vals[1] else "",
            "name": name_str,
            "weight": weight,
        })
    return rows


# -------------------- 错题模板 --------------------

WQ_TEMPLATE_COLS = ["书名", "页码", "题号", "关联知识点", "错误类型"]
WQ_TEMPLATE_NOTES = [
    "必填，如：李林880题（不存在将自动创建）",
    "必填，如：42",
    "必填，如：第3题",
    "可选，多个用分号隔开，如：等价无穷小代换;矩阵乘法",
    "可选，多个用分号隔开，如：计算错误;概念不清",
]


def generate_wq_template() -> bytes:
    """生成错题导入模板 (.xlsx)"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "错题导入模板"

    ws.append(WQ_TEMPLATE_COLS)
    _style_header(ws, WQ_TEMPLATE_COLS)

    ws.append(["李林880题", 42, "第3题", "等价无穷小代换;矩阵乘法", "计算错误"])
    ws.append(["660题", 78, "填空题第5题", "极限", ""])

    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 8
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 36
    ws.column_dimensions["E"].width = 28

    ws.append([])
    note_row = 5
    for idx, note in enumerate(WQ_TEMPLATE_NOTES, 1):
        cell = ws.cell(row=note_row, column=idx, value=note)
        cell.font = NOTE_FONT

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def parse_wq_excel(file_bytes: bytes) -> list[dict]:
    """解析错题 Excel，返回行列表"""
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes))
    ws = wb.active
    rows = []
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        vals = [v.strip() if isinstance(v, str) else v for v in row]
        book = vals[0] if len(vals) > 0 and vals[0] else ""
        page = vals[1] if len(vals) > 1 and vals[1] else None
        qno = vals[2] if len(vals) > 2 and vals[2] else None
        if not book or page is None or not qno:
            continue  # 跳过空行
        try:
            page_num = int(page)
        except (ValueError, TypeError):
            continue
        rows.append({
            "row": row_idx - 1,
            "book_name": str(book).strip(),
            "page_number": page_num,
            "question_no": str(qno).strip(),
            "kp_names": [s.strip() for s in str(vals[3]).split(";") if s.strip()] if len(vals) > 3 and vals[3] else [],
            "et_names": [s.strip() for s in str(vals[4]).split(";") if s.strip()] if len(vals) > 4 and vals[4] else [],
        })
    return rows

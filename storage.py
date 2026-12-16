"""
storage.py — Lưu nhật kí học tập vào SQLite (file ai4edu.db cạnh app.py).

Mỗi hành động của học sinh là một "sự kiện" (event): trả lời đúng/sai, viết lí do,
mở gợi ý, xem lời giải bước, AI chẩn đoán. Dữ liệu này là nguồn cho biểu đồ tiến bộ
của học sinh và bảng điều khiển của giáo viên (đánh giá quá trình).

Lưu ý: trên Streamlit Community Cloud, file .db bị xóa khi app khởi động lại.
Với bản demo như vậy là đủ; bản thật nên dùng cơ sở dữ liệu ngoài (VD: Postgres).
"""

import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).with_name("ai4edu.db")

# Các loại sự kiện được ghi lại
KINDS = ("correct", "wrong", "reason", "hint", "reveal", "diagnosis")


def _connect(db_path=None):
    """Mở kết nối tới file SQLite (tạo mới nếu chưa có)."""
    return sqlite3.connect(db_path or DB_PATH)


def init(db_path=None):
    """Tạo hai bảng nếu chưa có: events (nhật kí) và assignments (bài GV giao)."""
    with _connect(db_path) as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,             -- thời điểm
                student TEXT NOT NULL,        -- tên học sinh
                problem_id TEXT NOT NULL,     -- mã bài (yagi, cay, hdt…)
                step INTEGER NOT NULL,        -- số thứ tự bước (bắt đầu từ 1)
                kind TEXT NOT NULL,           -- loại sự kiện (xem KINDS)
                competency TEXT,              -- chỉ báo năng lực chính của bước
                competency2 TEXT,             -- chỉ báo phụ (nếu có)
                attempt INTEGER,              -- lần thử thứ mấy
                answer TEXT,                  -- câu trả lời của HS
                code TEXT,                    -- mã lỗi (schema v3.1)
                detail TEXT,                  -- mô tả lỗi
                text TEXT                     -- lí do HS viết / nhận xét của AI
            )"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                student TEXT NOT NULL,
                problem_id TEXT NOT NULL,
                note TEXT
            )"""
        )


def log(student, problem_id, step, kind, competency=None, competency2=None,
        attempt=None, answer=None, code=None, detail=None, text=None, db_path=None):
    """Ghi một sự kiện vào nhật kí."""
    if kind not in KINDS:
        raise ValueError(f"Loại sự kiện không hợp lệ: {kind}")
    with _connect(db_path) as con:
        con.execute(
            "INSERT INTO events (ts, student, problem_id, step, kind, competency, competency2,"
            " attempt, answer, code, detail, text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), student, problem_id, int(step), kind,
             competency, competency2, attempt,
             None if answer is None else str(answer), code, detail, text),
        )


def get_events(student=None, db_path=None):
    """Đọc nhật kí thành bảng pandas (mới nhất ở cuối). Lọc theo học sinh nếu có."""
    with _connect(db_path) as con:
        if student:
            return pd.read_sql_query(
                "SELECT * FROM events WHERE student = ? ORDER BY id", con, params=(student,))
        return pd.read_sql_query("SELECT * FROM events ORDER BY id", con)


def assign(student, problem_id, note="", db_path=None):
    """GV giao một bài cho học sinh (không giao trùng)."""
    with _connect(db_path) as con:
        exists = con.execute(
            "SELECT 1 FROM assignments WHERE student = ? AND problem_id = ?", (student, problem_id)
        ).fetchone()
        if not exists:
            con.execute(
                "INSERT INTO assignments (ts, student, problem_id, note) VALUES (?,?,?,?)",
                (datetime.now().isoformat(timespec="seconds"), student, problem_id, note),
            )


def get_assignments(student, db_path=None):
    """Danh sách bài đã giao cho một học sinh."""
    with _connect(db_path) as con:
        return pd.read_sql_query(
            "SELECT * FROM assignments WHERE student = ? ORDER BY id", con, params=(student,))


def reset(db_path=None):
    """Xóa toàn bộ dữ liệu demo."""
    init(db_path)
    with _connect(db_path) as con:
        con.execute("DELETE FROM events")
        con.execute("DELETE FROM assignments")

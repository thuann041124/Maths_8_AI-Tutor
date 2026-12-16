"""
test_tutor.py — Kiểm thử tự động cho logic gia sư và nhật kí (chạy: pytest -q).
"""

import pytest

import content_en
import content_vi
import storage
import tutor


# ---------- Đọc số ----------
@pytest.mark.parametrize("text, expected", [
    ("5", 5.0), ("2,5", 2.5), ("2.5", 2.5), ("−25", -25.0), (" 16 ", 16.0), ("0,02", 0.02),
])
def test_parse_number(text, expected):
    assert tutor.parse_number(text) == pytest.approx(expected)


@pytest.mark.parametrize("text", ["", "abc", None, "1,2,3"])
def test_parse_number_invalid(text):
    assert tutor.parse_number(text) is None


# ---------- Nội dung EN và VI phải khớp nhau ----------
def test_content_same_structure():
    assert content_en.PROBLEMS.keys() == content_vi.PROBLEMS.keys()
    assert content_en.UI.keys() == content_vi.UI.keys()
    for pid in content_en.PROBLEMS:
        en, vi = content_en.PROBLEMS[pid]["steps"], content_vi.PROBLEMS[pid]["steps"]
        assert len(en) == len(vi)
        for a, b in zip(en, vi):
            if "answer" in a:  # bước trả lời mở không có đáp án cố định
                assert a["answer"] == b["answer"]
            assert a["competency"] == b["competency"]
            assert a.get("wrong", {}).keys() == b.get("wrong", {}).keys()


def test_every_step_competency_is_known():
    known = {k for c in content_en.COMPETENCIES.values() for k, *_ in c["indicators"]}
    for p in content_en.PROBLEMS.values():
        for s in p["steps"]:
            assert s["competency"] in known
            assert s.get("competency2") in known | {None}


# ---------- Kiểm tra đáp án ----------
def test_check_answer_number_and_common_error():
    step = content_en.PROBLEMS["yagi"]["steps"][2]   # 11.10 + 0.08t = 11.50
    assert tutor.check_answer(step, 5) == (True, None)
    ok, info = tutor.check_answer(step, 0.4)
    assert not ok and info["code"] == "P16"           # quên chia cho hệ số
    ok, info = tutor.check_answer(step, 7)
    assert not ok and info is None                    # sai không nằm trong danh sách lỗi hay gặp


def test_check_answer_choice():
    step = content_en.PROBLEMS["trick"]["steps"][3]   # (x + 3)² − x² − 9
    assert tutor.check_answer(step, 0)[0]
    assert tutor.check_answer(step, 1)[1]["code"] == "F6"


# ---------- Luồng gia sư: sai -> hỏi vì sao -> liên hệ -> làm lại ----------
def test_wrong_then_reason_then_fix():
    log = []
    st = tutor.new_state("yagi", content_en)
    tutor.submit(st, content_en, 0, lambda **k: log.append(k))
    assert st["i"] == 1 and st["first_ok"] == 1

    lg = lambda **k: log.append(k)
    tutor.submit(st, content_en, 1, lg)               # h = 11.10 + 8t (lẫn đơn vị)
    assert st["pending"] is not None
    assert st["msgs"][-1]["act"] == "act_focus"
    tutor.submit(st, content_en, 0, lg)               # đang chờ lí do: không nhận đáp án
    assert st["i"] == 1

    tutor.submit_reason(st, content_en, "8 cm so I wrote 8", lg)
    acts = [m["act"] for m in st["msgs"][-2:]]
    assert acts == ["act_connect", "act_rethink"]
    tutor.submit(st, content_en, 0, lg)
    assert st["i"] == 2 and st["msgs"][-2]["act"] == "act_fixed"
    kinds = [e["kind"] for e in log]
    assert kinds == ["correct", "wrong", "reason", "correct"]


def test_reveal_after_three_wrong():
    st = tutor.new_state("hdt", content_en)
    tutor.submit(st, content_en, 0)
    for _ in range(3):                                # bước 2: (0 − 5)² — trả lời −25 ba lần
        tutor.submit(st, content_en, -25)
        tutor.submit_reason(st, content_en, "")
    assert st["i"] == 2
    assert any(m["act"] == "act_worked" for m in st["msgs"])


@pytest.mark.parametrize("pid", list(content_en.PROBLEMS))
@pytest.mark.parametrize("content", [content_en, content_vi])
def test_full_run_every_challenge(pid, content):
    """Trả lời đúng mọi bước của mọi thử thách (cả EN và VI): phải hoàn thành, 3 sao."""
    st = tutor.new_state(pid, content)
    steps = content.PROBLEMS[pid]["steps"]
    for s in steps:
        tutor.submit(st, content, s["model_answer"] if s["type"] == "text" else s["answer"])
    assert st["done"] and st["first_ok"] == len(steps)
    assert st["results"] == ["first"] * len(steps)
    assert st["msgs"][-1]["act"] == "act_summary"


def test_station_challenges_exist():
    for content in (content_en, content_vi):
        ids = [p for s in content.STATIONS for p in s["challenges"]]
        assert sorted(ids) == sorted(content.PROBLEMS)
        for pid in ids:
            assert content.PROBLEMS[pid]["station"] in {s["id"] for s in content.STATIONS}


def test_open_step_keywords():
    st = tutor.new_state("yagi", content_en)
    for s in content_en.PROBLEMS["yagi"]["steps"][:5]:
        tutor.submit(st, content_en, s["answer"])
    tutor.submit(st, content_en, "no idea")
    assert not st["done"]
    tutor.submit(st, content_en, "The rise was not constant, it slowed down")
    assert st["done"]


def test_hints():
    st = tutor.new_state("yagi", content_en)
    assert tutor.hints_left(st, content_en) == 2
    tutor.use_hint(st, content_en)
    tutor.use_hint(st, content_en)
    tutor.use_hint(st, content_en)
    assert tutor.hints_left(st, content_en) == 0


# ---------- Nhật kí SQLite ----------
def test_storage_roundtrip(tmp_path):
    db = tmp_path / "t.db"
    storage.init(db)
    storage.log("An", "yagi", 2, "wrong", competency="MM1.3", attempt=1, answer="h = 11.10 + 8t", code="W", db_path=db)
    storage.assign("An", "b4", "note", db_path=db)
    storage.assign("An", "b4", "note", db_path=db)    # không giao trùng
    assert len(storage.get_events("An", db)) == 1
    assert len(storage.get_assignments("An", db)) == 1
    storage.reset(db)
    assert storage.get_events(db_path=db).empty

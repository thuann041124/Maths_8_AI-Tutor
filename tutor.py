"""
tutor.py — "Bộ não" của gia sư AI theo từng bước (không phụ thuộc giao diện).

Quy trình ở mỗi bước:
  1. HS trả lời.
  2. Đúng  -> khen, giải thích ngắn, sang bước tiếp.
     Sai   -> (a) tập trung vào chỗ sai và hỏi "Vì sao em nghĩ vậy?"
              (b) HS viết lí do -> AI phản hồi đúng lí do đó, liên hệ kiến thức đã học
              (c) đặt câu hỏi tái tư duy để HS tự sửa, rồi cho làm lại bước đó.
  3. Sai đến lần thứ 3 -> cùng xem lời giải bước, đánh dấu cần ôn, sang bước tiếp.
Mọi hành động đều được ghi vào nhật kí (qua hàm logger) để phân tích tiến bộ.

Tách riêng phần này khỏi app.py giúp kiểm thử tự động bằng pytest (xem test_tutor.py).
"""

MAX_ATTEMPTS = 3       # số lần sai tối đa của một bước trắc nghiệm/điền số
MAX_TEXT_ATTEMPTS = 2  # số lần thử tối đa của một bước trả lời mở


# ---------------------------------------------------------------------------
# Xử lí số và kiểm tra đáp án
# ---------------------------------------------------------------------------
def parse_number(text):
    """Đọc số do HS gõ: chấp nhận dấu phẩy thập phân (2,5), dấu trừ '−', khoảng trắng.
    Trả về float hoặc None nếu không đọc được."""
    if text is None:
        return None
    s = str(text).strip().replace("−", "-").replace("–", "-").replace(" ", "")
    if s.count(",") == 1 and "." not in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def fmt_num(x, lang="en"):
    """Viết số gọn: 5.0 -> '5', 0.4 -> '0.4' (tiếng Việt: '0,4')."""
    s = f"{x:.6g}"
    return s.replace(".", ",") if lang == "vi" else s


def check_answer(step, value):
    """Kiểm tra một câu trả lời.
    Trả về (đúng/sai, thông tin lỗi hay gặp hoặc None).
    - choice: value là chỉ số phương án (0, 1, 2…)
    - number: value là số thực
    - text  : value là chuỗi, đúng nếu chứa ít nhất một từ khóa
    """
    kind = step["type"]
    if kind == "choice":
        ok = int(value) == step["answer"]
        return ok, (None if ok else step.get("wrong", {}).get(int(value)))
    if kind == "number":
        tol = step.get("tolerance", 0) or 1e-9
        if abs(value - step["answer"]) <= tol:
            return True, None
        for key, info in step.get("wrong", {}).items():
            if abs(value - key) <= 1e-9:
                return False, info
        return False, None
    if kind == "text":
        low = str(value).lower()
        return any(k.lower() in low for k in step.get("keywords", [])), None
    raise ValueError(f"Loại bước không hợp lệ: {kind}")


# ---------------------------------------------------------------------------
# Trạng thái một lượt làm bài
# ---------------------------------------------------------------------------
def new_state(pid, content):
    """Tạo trạng thái mới cho bài pid."""
    p = content.PROBLEMS[pid]
    st = {
        "pid": pid, "i": 0, "att": 0, "hint": 0, "first_ok": 0, "done": False,
        "pending": None,   # lỗi đang chờ HS giải thích lí do
        "results": [],     # kết quả từng bước: "first" (đúng ngay), "fixed" (tự sửa), "review" (cần ôn)
        "msgs": [],
    }
    _ai(st, "act_start", content.UI["start_msg"])
    _ask_step(st, content, p["steps"][0])
    return st


def _ai(st, act, text):
    st["msgs"].append({"role": "ai", "act": act, "text": text})


def _me(st, text):
    st["msgs"].append({"role": "student", "act": None, "text": text})


def _ask_step(st, content, step):
    _ai(st, "act_question", step["question"])


def current_step(st, content):
    return content.PROBLEMS[st["pid"]]["steps"][st["i"]]


def show_answer(step, value, lang):
    """Chuỗi hiển thị câu trả lời của HS."""
    if step["type"] == "choice":
        return step["options"][int(value)]
    if step["type"] == "number":
        return fmt_num(value, lang)
    return str(value)


def _log(logger, st, step, kind, **kw):
    if logger:
        logger(problem_id=st["pid"], step=st["i"] + 1, kind=kind,
               competency=step["competency"], competency2=step.get("competency2"), **kw)


def _advance(st, content):
    """Sang bước tiếp theo hoặc kết thúc bài."""
    steps = content.PROBLEMS[st["pid"]]["steps"]
    st["i"] += 1
    st["att"], st["hint"], st["pending"] = 0, 0, None
    if st["i"] >= len(steps):
        st["done"] = True
        _ai(st, "act_summary", content.UI["summary"].format(n=len(steps), ok=st["first_ok"]))
    else:
        _ask_step(st, content, steps[st["i"]])


# ---------------------------------------------------------------------------
# Các hành động của HS
# ---------------------------------------------------------------------------
def submit(st, content, value, logger=None, ai=None):
    """HS nộp câu trả lời cho bước hiện tại. ai: module ai_client (hoặc None)."""
    if st["done"] or st["pending"]:
        return
    p = content.PROBLEMS[st["pid"]]
    step = current_step(st, content)
    lang = content.LANG
    _me(st, show_answer(step, value, lang))
    st["att"] += 1

    if step["type"] == "text":
        _submit_text(st, content, p, step, value, logger, ai)
        return

    ok, info = check_answer(step, value)
    if ok:
        if st["att"] == 1:
            st["first_ok"] += 1
        _log(logger, st, step, "correct", attempt=st["att"], answer=show_answer(step, value, lang))
        _ai(st, "act_correct" if st["att"] == 1 else "act_fixed", step["correct_note"])
        st["results"].append("first" if st["att"] == 1 else "fixed")
        _advance(st, content)
        return

    info = info or {"code": "U", "desc": "", **step["generic"]}
    _log(logger, st, step, "wrong", attempt=st["att"], answer=show_answer(step, value, lang),
         code=info.get("code"), detail=info.get("desc"))
    # (a) Tập trung vào chỗ sai và hỏi lí do
    _ai(st, "act_focus", info["why"])
    st["pending"] = {"answer": show_answer(step, value, lang), "info": info}


def submit_reason(st, content, reason, logger=None, ai=None):
    """HS giải thích vì sao mình nghĩ vậy. AI phản hồi, liên hệ kiến thức, hỏi lại."""
    if not st["pending"]:
        return
    p = content.PROBLEMS[st["pid"]]
    step = current_step(st, content)
    info, answer = st["pending"]["info"], st["pending"]["answer"]
    reason = (reason or "").strip() or content.UI["no_reason"]
    _me(st, reason)
    _log(logger, st, step, "reason", attempt=st["att"], answer=answer, code=info.get("code"), text=reason)

    fb = ai.respond_to_reason(content.LANG, p, step, answer, reason, info) if ai else None
    if fb is not None:
        # (b) AI thật phản hồi đúng vào lí do HS viết
        _ai(st, "act_reply", fb.feedback)
        _ai(st, "act_connect", fb.connect)
        retry = fb.question
        _log(logger, st, step, "diagnosis", attempt=st["att"], code=info.get("code"), text=fb.diagnosis)
    else:
        # (b) Kịch bản: liên hệ kiến thức đã học
        _ai(st, "act_connect", info["link"])
        retry = info["retry"]
    st["pending"] = None

    if st["att"] >= MAX_ATTEMPTS:
        # Sai 3 lần: cùng xem lời giải bước rồi đi tiếp
        a = step["options"][step["answer"]] if step["type"] == "choice" else fmt_num(step["answer"], content.LANG)
        _log(logger, st, step, "reveal", attempt=st["att"])
        _ai(st, "act_worked", content.UI["worked"].format(a=a, note=step["correct_note"]))
        st["results"].append("review")
        _advance(st, content)
    else:
        # (c) Câu hỏi tái tư duy, cho làm lại bước này
        _ai(st, "act_rethink", f"{retry} {content.UI['try_again']}")


def _submit_text(st, content, p, step, text, logger, ai):
    """Chấm bước trả lời mở: ưu tiên AI, nếu không có thì so từ khóa."""
    g = ai.grade_open(content.LANG, p, step, text) if ai else None
    passed = g.passed if g is not None else check_answer(step, text)[0]
    if passed:
        if st["att"] == 1:
            st["first_ok"] += 1
        _log(logger, st, step, "correct", attempt=st["att"], answer=text)
        _ai(st, "act_feedback", g.comment if g else content.UI["open_ok"])
        _ai(st, "act_reference", step["model_answer"])
        _ai(st, "act_correct", step["correct_note"])
        st["results"].append("first" if st["att"] == 1 else "fixed")
        _advance(st, content)
        return
    _log(logger, st, step, "wrong", attempt=st["att"], answer=text, code="R", detail="open answer missing key idea")
    _ai(st, "act_feedback", g.comment if g else content.UI["open_not"])
    if st["att"] >= MAX_TEXT_ATTEMPTS:
        _log(logger, st, step, "reveal", attempt=st["att"])
        _ai(st, "act_reference", step["model_answer"])
        st["results"].append("review")
        _advance(st, content)
    else:
        _ai(st, "act_rethink", (g.question if g and g.question else step["retry_hint"]))


def use_hint(st, content, logger=None):
    """HS mở một gợi ý của bước hiện tại."""
    if st["done"]:
        return
    step = current_step(st, content)
    hints = step.get("hints", [])
    if st["hint"] < len(hints):
        _ai(st, "act_hint", hints[st["hint"]])
        st["hint"] += 1
        _log(logger, st, step, "hint")


def hints_left(st, content):
    if st["done"]:
        return 0
    return len(current_step(st, content).get("hints", [])) - st["hint"]

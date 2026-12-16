"""
app.py — AI4Edu Math 8: học Toán 8 theo năng lực trên một bản đồ thử thách, có gia sư AI từng bước.

Chạy trên máy:   streamlit run app.py
Cấu trúc:
  app.py         giao diện: thanh trên cùng, bản đồ trạm, màn làm bài, kết quả, trang giáo viên
  quest_map.py   vẽ bản đồ thử thách bằng SVG
  content_en.py  nội dung tiếng Anh   | content_vi.py  nội dung tiếng Việt
  tutor.py       logic gia sư từng bước (hỏi "vì sao", liên hệ kiến thức, hỏi lại)
  ai_client.py   gọi Claude (không bắt buộc)
  storage.py     nhật kí học tập SQLite
  analytics.py   số liệu và biểu đồ
"""

import html

import plotly.graph_objects as go
import streamlit as st

import ai_client
import analytics as an
import content_en
import content_vi
import quest_map
import storage
import tutor

st.set_page_config(page_title="AI4Edu Math 8", page_icon="🧭", layout="wide")
storage.init()

# ---------------------------------------------------------------------------
# CSS: font Nunito, nền sáng, thẻ bo tròn, nút đáp án to
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@500;600;700;800;900&display=swap');
html, body, .stApp, .stMarkdown, button, input, textarea, select, [data-testid="stMetricValue"] {
  font-family: 'Nunito', sans-serif !important;
}
.stApp { background: linear-gradient(180deg, #e0f2fe 0%, #f0f9ff 45%, #fefce8 100%); }
.block-container { padding-top: 3.2rem; max-width: 1180px; }
.stMarkdown p, .stMarkdown li { font-size: 16px; line-height: 1.55; }
h1 { font-size: 30px !important; font-weight: 900 !important; color: #0f172a; }
h2 { font-size: 22px !important; font-weight: 800 !important; }
h3 { font-size: 19px !important; font-weight: 800 !important; }
.sub { color: #475569; font-size: 16px; margin: -8px 0 16px 0; }
.note { color: #64748b; font-size: 13.5px; }
.brand { font-size: 22px; font-weight: 900; color: #0f172a; padding-top: 4px; }
.brand span { color: #f97316; }
/* Thẻ trắng: mọi container có key bắt đầu bằng "card" */
[class*="st-key-card"] { background: #fff; border-radius: 22px; padding: 18px 20px;
  box-shadow: 0 6px 22px rgba(15, 23, 42, .07); }
.tag { display: inline-block; padding: 3px 10px; margin: 2px 4px 2px 0; border-radius: 999px;
       font-size: 13px; font-weight: 800; background: #f1f5f9; color: #334155; white-space: nowrap; }
.tag.TR { background: #f3e8ff; color: #7c3aed; }
.tag.PS { background: #e0f2fe; color: #0369a1; }
.tag.MM { background: #ffedd5; color: #c2410c; }
.tag.gold { background: #fef9c3; color: #a16207; }
.banner { border-radius: 24px; padding: 22px 26px; color: #fff; margin-bottom: 14px; }
.banner h1 { color: #fff !important; margin: 0 0 4px 0; font-size: 30px !important; }
.banner p { color: #fff; opacity: .95; margin: 0; font-size: 16.5px; }
.banner .tag { background: rgba(255,255,255,.25); color: #fff; }
.icon-big { font-size: 42px; line-height: 1; }
.stars { color: #f59e0b; font-size: 20px; letter-spacing: 2px; }
.stars .off { color: #cbd5e1; }
.pill { display: inline-block; background: linear-gradient(90deg, #4f46e5, #2563eb); color: #fff; font-weight: 900;
        font-size: 18px; padding: 8px 26px; border-radius: 999px; border: 3px solid #fbbf24; }
.saved { display: inline-block; background: #dcfce7; color: #15803d; font-weight: 800; font-size: 14px;
         padding: 7px 14px; border-radius: 999px; float: right; }
.question { font-size: 21px; font-weight: 800; color: #0f172a; line-height: 1.45; margin: 4px 0 10px 0; }
.bubble { border-radius: 18px; padding: 11px 15px; margin: 8px 0; font-size: 16px; line-height: 1.5; }
.bubble b { display: block; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 2px; }
.bubble.ai { background: #eef2ff; color: #1e1b4b; border-top-left-radius: 4px; margin-right: 40px; }
.bubble.ai.good { background: #dcfce7; color: #14532d; }
.bubble.ai.warn { background: #fff7ed; color: #7c2d12; }
.bubble.me { background: #0ea5e9; color: #fff; border-top-right-radius: 4px; width: fit-content; max-width: 75%; margin-left: auto; font-weight: 700; }
.palette { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin: 6px 0 10px 0; }
.palette div { border-radius: 14px; text-align: center; padding: 10px 0; font-weight: 900; font-size: 18px;
               border: 2px solid #e2e8f0; color: #64748b; background: #fff; }
.palette .now { border-color: #4f46e5; color: #4f46e5; box-shadow: 0 0 0 3px #e0e7ff; }
.palette .first { background: #22c55e; border-color: #22c55e; color: #fff; }
.palette .fixed { background: #38bdf8; border-color: #38bdf8; color: #fff; }
.palette .review { background: #fbbf24; border-color: #fbbf24; color: #fff; }
.legend span { display: inline-block; font-size: 13px; margin: 2px 10px 2px 0; color: #475569; }
.legend i { display: inline-block; width: 12px; height: 12px; border-radius: 4px; margin-right: 5px; vertical-align: -1px; }
.cyc { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 14px; }
.cyc div { background: #fff; border: 2px solid #fed7aa; border-radius: 16px; padding: 10px 12px; font-size: 14px; }
.cyc b { display: block; font-size: 15px; color: #c2410c; }
/* Nút */
.stButton button { border-radius: 14px; font-weight: 800; }
.stButton button[kind="primary"], [data-testid="stFormSubmitButton"] button { background: linear-gradient(90deg, #f97316, #ec4899); border: 0; color: #fff; }
[class*="st-key-opts"] .stButton button { justify-content: flex-start; min-height: 58px; font-size: 17px; font-weight: 700;
  background: #fff; border: 2px solid #e2e8f0; border-radius: 18px; text-align: left; }
[class*="st-key-opts"] .stButton button div, [class*="st-key-opts"] .stButton button p {
  justify-content: flex-start; text-align: left; font-size: 17px; font-weight: 700; width: 100%; }
[class*="st-key-opts"] .stButton button:hover { border-color: #6366f1; background: #eef2ff; color: #3730a3; }
@media (max-width: 760px) { .cyc { grid-template-columns: 1fr 1fr; } }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Thanh trên cùng: tên app, ngôn ngữ, vai trò, cài đặt
# ---------------------------------------------------------------------------
ss = st.session_state
ss.setdefault("role_i", 0)
ss.setdefault("view", ("map", None))   # ("map", None) | ("station", "TR") | ("play", "trick")

top = st.columns([2.6, 1.6, 1.6, 0.7], vertical_alignment="center")
top[0].markdown('<div class="brand">🧭 AI4Edu <span>Math 8</span></div>', unsafe_allow_html=True)
lang = top[1].segmented_control("lang", ["English", "Tiếng Việt"], default="English", key="lang",
                                label_visibility="collapsed") or "English"
C = content_vi if lang == "Tiếng Việt" else content_en
UI = C.UI
role = top[2].segmented_control("role", [f"🎒 {UI['student']}", f"🍎 {UI['teacher']}"],
                                default=[f"🎒 {UI['student']}", f"🍎 {UI['teacher']}"][ss.role_i],
                                key=f"role_{C.LANG}", label_visibility="collapsed")
if role is not None:  # bấm lại nút đang chọn sẽ trả về None: giữ vai trò cũ
    ss.role_i = 1 if UI["teacher"] in role else 0
TEACHER = ss.role_i == 1
with top[3].popover("⚙️", help=UI["settings"]):
    st.markdown(f"**{UI['me_teacher'] if TEACHER else UI['me_student']}**")
    if ai_client.is_live():
        st.success(UI["ai_live"])
    else:
        st.info(UI["ai_scripted"])
    st.caption(UI["sample_note"])
    if st.button(UI["reset_demo"], icon=":material/delete:"):
        storage.reset()
        for k in [k for k in ss if str(k).startswith("tutor_")]:
            del ss[k]
        ss.view = ("map", None)
        st.rerun()

ME = an.ME
ACT_ICON = {"act_start": "👋", "act_question": "❓", "act_correct": "✅", "act_fixed": "🌟", "act_focus": "🔍",
            "act_connect": "🔗", "act_rethink": "🔄", "act_reply": "💬", "act_hint": "💡", "act_worked": "📘",
            "act_summary": "🏁", "act_feedback": "📝", "act_reference": "📘"}
GOOD = {"act_correct", "act_fixed", "act_summary"}
WARN = {"act_focus", "act_rethink"}


def lab(code):
    """Mã chỉ báo hiển thị theo ngôn ngữ (TR1 -> TD1 khi tiếng Việt)."""
    return C.CODE_LABEL.get(code, code)


def tags(codes):
    return "".join(f'<span class="tag {k[:2]}">{lab(k)}</span>' for k in codes)


def stars_html(n, total=3, size=20):
    return f'<span class="stars" style="font-size:{size}px">' + "★" * n + f'<span class="off">{"★" * (total - n)}</span></span>'


def header(title, sub=""):
    st.title(title)
    if sub:
        st.markdown(f'<div class="sub">{sub}</div>', unsafe_allow_html=True)


def events():
    return storage.get_events()


def tutor_state(pid):
    key = f"tutor_{C.LANG}_{pid}"
    if key not in ss:
        ss[key] = tutor.new_state(pid, C)
    return ss[key]


def station_of(sid):
    return next(s for s in C.STATIONS if s["id"] == sid)


def topic_name(tid):
    for s in C.STRANDS:
        for t in s["topics"]:
            if t["id"] == tid:
                return t["name"]
    return tid


def logger(**kw):
    storage.log(student=ME, **kw)


def go_to(view, arg=None):
    ss.view = (view, arg)
    st.rerun()


def problem_codes(p):
    codes = []
    for s in p["steps"]:
        for k in (s["competency"], s.get("competency2")):
            if k and k not in codes:
                codes.append(k)
    return codes


# ===========================================================================
# HỌC SINH: BẢN ĐỒ -> TRẠM -> LÀM BÀI
# ===========================================================================
def view_map():
    stats = an.challenge_stats(events(), C)
    header(UI["map_title"], UI["map_sub"])
    st.markdown(quest_map.map_svg(C, stats, UI["p_map"]), unsafe_allow_html=True)
    st.write("")
    assigned = set(storage.get_assignments(ME)["problem_id"])
    cols = st.columns(3)
    for n, (col, s) in enumerate(zip(cols, C.STATIONS), start=1):
        with col, st.container(key=f"card_st_{s['id']}"):
            done = sum(stats[p]["done"] for p in s["challenges"])
            star = sum(stats[p]["stars"] for p in s["challenges"])
            flag = " 📌" if assigned & set(s["challenges"]) else ""
            st.markdown(
                f'<div style="border-left:8px solid {s["color"]};padding-left:12px">'
                f'<div class="note" style="font-weight:800;color:{s["color"]}">{UI["station_word"]} {n} · '
                f'{lab(s["id"])}{flag}</div><h3 style="margin:2px 0">{s["name"]}</h3>'
                f'<div class="note" style="font-size:14.5px">{s["tagline"]}</div></div>', unsafe_allow_html=True)
            st.markdown(f'{UI["done_n"].format(d=done, n=len(s["challenges"]))} &nbsp; {stars_html(min(star, 3 * len(s["challenges"])), 3 * len(s["challenges"]))}',
                        unsafe_allow_html=True)
            if st.button(UI["enter"], key=f"enter_{s['id']}", type="primary", use_container_width=True):
                go_to("station", s["id"])


def view_station(sid):
    s = station_of(sid)
    stats = an.challenge_stats(events(), C)
    assigned = set(storage.get_assignments(ME)["problem_id"])
    if st.button(f"← {UI['back_map']}"):
        go_to("map")
    n = [x["id"] for x in C.STATIONS].index(sid) + 1
    inds = "".join(f'<span class="tag">{lab(k)} · {C.SHORT[k]}</span>' for k, *_ in C.COMPETENCIES[sid]["indicators"])
    st.markdown(
        f'<div class="banner" style="background:linear-gradient(110deg,{s["color"]},#ec4899)">'
        f'<div class="note" style="color:#fff;font-weight:800">{UI["station_word"]} {n} · {C.COMPETENCIES[sid]["name"]}</div>'
        f'<h1>{s["name"]}</h1><p>{s["tagline"]}</p><div style="margin-top:10px">{inds}</div></div>', unsafe_allow_html=True)
    if sid == "MM":
        st.markdown('<div class="cyc">' + "".join(
            f'<div><b>{i}. {name}</b>{codes}<br><span class="note">{desc}</span></div>'
            for i, (name, codes, desc) in enumerate(C.MODELING_CYCLE, start=1)) + "</div>", unsafe_allow_html=True)
    st.markdown(" ".join(f"✔️ {r}" for r in UI["rules"]))
    cols = st.columns(len(s["challenges"]))
    for col, pid in zip(cols, s["challenges"]):
        p, stt = C.PROBLEMS[pid], stats[pid]
        with col, st.container(key=f"card_ch_{pid}"):
            pin = f'<span class="tag gold">📌 {UI["assigned_tag"]}</span>' if pid in assigned else ""
            st.markdown(f'<div class="icon-big">{p["icon"]}</div><h3 style="margin:6px 0 2px">{p["title"]}</h3>'
                        f'<div style="font-size:16px;color:#334155;margin-bottom:8px">{p["hook"]}</div>'
                        f'{pin}{tags(problem_codes(p))}', unsafe_allow_html=True)
            st.progress(stt["steps_done"] / stt["n"], text=UI["steps_done"].format(d=stt["steps_done"], n=stt["n"]))
            st.markdown(stars_html(stt["stars"]), unsafe_allow_html=True)
            label = UI["replay"] if stt["done"] else UI["continue"] if f"tutor_{C.LANG}_{pid}" in ss else UI["start"]
            if st.button(f"▶ {label}", key=f"go_{pid}", type="primary", use_container_width=True):
                if stt["done"] or tutor_state(pid)["done"]:
                    ss[f"tutor_{C.LANG}_{pid}"] = tutor.new_state(pid, C)
                go_to("play", pid)


def bubble(msg):
    text = html.escape(msg["text"])
    if msg["role"] == "student":
        return f'<div class="bubble me">{text}</div>'
    cls = "good" if msg["act"] in GOOD else "warn" if msg["act"] in WARN else ""
    return f'<div class="bubble ai {cls}"><b>{ACT_ICON.get(msg["act"], "🤖")} {UI[msg["act"]]}</b>{text}</div>'


def step_feed(stt):
    """Tách hội thoại: phản hồi bước trước (hiện ở trên) và trao đổi của bước hiện tại."""
    msgs = stt["msgs"]
    q_idx = max(i for i, m in enumerate(msgs) if m["act"] == "act_question")
    prev = []
    j = q_idx - 1
    while j >= 0 and msgs[j]["role"] == "ai" and msgs[j]["act"] not in ("act_question", "act_start"):
        prev.insert(0, msgs[j])
        j -= 1
    return prev, msgs[q_idx + 1:]


def palette_html(stt, n):
    cells = []
    for k in range(n):
        res = stt["results"][k] if k < len(stt["results"]) else None
        cls = res or ("now" if k == stt["i"] and not stt["done"] else "")
        cells.append(f'<div class="{cls}">{k + 1}</div>')
    legend = "".join(f'<span><i style="background:{c}"></i>{UI[k]}</span>' for k, c in
                     [("lg_now", "#e0e7ff"), ("lg_first", "#22c55e"), ("lg_fixed", "#38bdf8"), ("lg_review", "#fbbf24"), ("lg_todo", "#e2e8f0")])
    return f'<div class="palette">{"".join(cells)}</div><div class="legend">{legend}</div>'


def view_play(pid):
    p = C.PROBLEMS[pid]
    stt = tutor_state(pid)
    steps = p["steps"]
    ai = ai_client if ai_client.is_live() else None
    s = station_of(p["station"])

    bar = st.columns([1, 1, 1], vertical_alignment="center")
    if bar[0].button(f"← {UI['back_station']}"):
        go_to("station", p["station"])
    shown = min(stt["i"] + 1, len(steps))
    bar[1].markdown(f'<div style="text-align:center"><span class="pill">{UI["step_pill"].format(i=shown)} / {len(steps)}</span></div>',
                    unsafe_allow_html=True)
    bar[2].markdown(f'<span class="saved">✓ {UI["saved"]}</span>', unsafe_allow_html=True)

    left, right = st.columns([2.2, 1])
    with right:
        with st.container(key="card_palette"):
            st.markdown(f"### {UI['palette']}")
            st.markdown(palette_html(stt, len(steps)), unsafe_allow_html=True)
        with st.container(key="card_info"):
            st.markdown(f'<span class="tag" style="background:{s["light"]};color:{s["color"]}">{s["name"]}</span>'
                        f'<h3 style="margin:8px 0 4px">{p["icon"]} {p["title"]}</h3>', unsafe_allow_html=True)
            if not stt["done"]:
                step = tutor.current_step(stt, C)
                codes = [k for k in (step["competency"], step.get("competency2")) if k]
                st.markdown(f'<div class="note" style="font-weight:800">{UI["this_step"]}</div>' +
                            "".join(f'<span class="tag {k[:2]}">{lab(k)} · {C.SHORT[k]}</span>' for k in codes),
                            unsafe_allow_html=True)
                left_h = tutor.hints_left(stt, C)
                if st.button(UI["hint_btn"].format(n=left_h), disabled=left_h == 0 or bool(stt["pending"]),
                             icon=":material/lightbulb:", use_container_width=True):
                    tutor.use_hint(stt, C, logger)
                    st.rerun()

    with left:
        if stt["done"]:
            done_card(pid, stt, steps)
            return
        step = tutor.current_step(stt, C)
        prev, feed = step_feed(stt)
        with st.container(key="card_question"):
            with st.expander(f"📖 {UI['the_situation']}", expanded=stt["i"] == 0):
                st.markdown(p["text"])
                st.markdown(f"**{UI['big_q']}:** {p['ask']}")
                if p.get("sources"):
                    st.markdown(" · ".join(f"[{t}]({u})" for t, u in p["sources"]))
            st.markdown("".join(bubble(m) for m in prev), unsafe_allow_html=True)
            st.markdown(f'<div class="question">{html.escape(step["question"])}</div>', unsafe_allow_html=True)
            st.markdown("".join(bubble(m) for m in feed), unsafe_allow_html=True)
            answer_box(stt, step, pid, ai)
        with st.expander(f"💬 {UI['whole_chat']}"):
            st.markdown("".join(bubble(m) for m in stt["msgs"]), unsafe_allow_html=True)


def answer_box(stt, step, pid, ai):
    key = f"{C.LANG}_{pid}_{stt['i']}_{stt['att']}"
    if stt["pending"]:
        st.markdown(f"**🤔 {UI['why_q']}**")
        q = st.columns(len(C.QUICK_REASONS))
        for j, r in enumerate(C.QUICK_REASONS):
            if q[j].button(r, key=f"qr_{key}_{j}", use_container_width=True):
                with st.spinner(UI["thinking"]):
                    tutor.submit_reason(stt, C, r, logger, ai)
                st.rerun()
        with st.form(f"why_{key}", clear_on_submit=True, border=False):
            a, b = st.columns([3, 1])
            txt = a.text_input(UI["why_q"], placeholder=UI["why_ph"], label_visibility="collapsed")
            if b.form_submit_button(UI["send_reason"], type="primary", use_container_width=True):
                with st.spinner(UI["thinking"]):
                    tutor.submit_reason(stt, C, txt, logger, ai)
                st.rerun()
        return
    if step["type"] == "choice":
        with st.container(key=f"opts_{key}"):
            for j, opt in enumerate(step["options"]):
                if st.button(f"{'ABCD'[j]}  ·  {opt}", key=f"op_{key}_{j}", use_container_width=True):
                    tutor.submit(stt, C, j, logger, ai)
                    st.rerun()
    elif step["type"] == "number":
        with st.form(f"num_{key}", clear_on_submit=True, border=False):
            a, b = st.columns([3, 1])
            val = a.text_input(UI["num_ph"], placeholder=UI["num_ph"], label_visibility="collapsed")
            if b.form_submit_button(UI["check"], type="primary", use_container_width=True):
                x = tutor.parse_number(val)
                if x is None:
                    st.warning(UI["need_number"])
                else:
                    tutor.submit(stt, C, x, logger, ai)
                    st.rerun()
    else:
        with st.form(f"txt_{key}", clear_on_submit=True, border=False):
            val = st.text_area(UI["text_ph"], placeholder=UI["text_ph"], label_visibility="collapsed", height=100)
            if st.form_submit_button(UI["send"], type="primary") and val.strip():
                with st.spinner(UI["thinking"]):
                    tutor.submit(stt, C, val.strip(), logger, ai)
                st.rerun()


def done_card(pid, stt, steps):
    stats = an.challenge_stats(events(), C)[pid]
    flag = f"celebrated_{C.LANG}_{pid}_{id(stt)}"
    if flag not in ss:
        ss[flag] = True
        st.balloons()
    with st.container(key="card_done"):
        st.markdown(f'<div style="text-align:center"><div style="font-size:60px">🏆</div>'
                    f'<h2>{UI["well_done"]}</h2>{stars_html(stats["stars"], size=40)}'
                    f'<p style="font-size:17px;margin-top:10px">{html.escape(stt["msgs"][-1]["text"])}</p>'
                    f'<span class="tag gold" style="font-size:16px">+{stats["xp"]} {UI["xp"]}</span></div>',
                    unsafe_allow_html=True)
        a, b, c = st.columns(3)
        if a.button(f"🗺️ {UI['back_map']}", use_container_width=True):
            go_to("map")
        if b.button(f"📊 {UI['see_results']}", use_container_width=True, type="primary"):
            st.switch_page(PAGES["results"])
        if c.button(f"🔁 {UI['replay']}", use_container_width=True):
            ss[f"tutor_{C.LANG}_{pid}"] = tutor.new_state(pid, C)
            st.rerun()
    with st.expander(f"💬 {UI['whole_chat']}"):
        st.markdown("".join(bubble(m) for m in stt["msgs"]), unsafe_allow_html=True)


def page_map():
    view, arg = ss.view
    if view == "station":
        view_station(arg)
    elif view == "play":
        view_play(arg)
    else:
        view_map()


# ===========================================================================
# HỌC SINH: KẾT QUẢ
# ===========================================================================
def page_results():
    ev = events()
    mine = ev[ev["student"] == ME] if not ev.empty else ev
    stats = an.challenge_stats(ev, C)
    m = an.mastery(ME, ev)
    header(UI["res_title"], UI["res_sub"])
    k = st.columns(4)
    k[0].metric(f"⚡ {UI['xp']}", sum(x["xp"] for x in stats.values()))
    k[1].metric(f"⭐ {UI['stars']}", f"{sum(x['stars'] for x in stats.values())}/{3 * len(stats)}")
    k[2].metric(f"🏁 {UI['challenges_done']}", f"{sum(x['done'] for x in stats.values())}/{len(stats)}")
    rate = an.first_try_rate(ev)
    k[3].metric(f"🎯 {UI['kpi_first']}", "–" if rate is None else f"{rate}%")

    with st.container(key="card_gauges"):
        st.markdown(f"### {UI['comp_now']}")
        g = st.columns(3)
        for col, s in zip(g, C.STATIONS):
            col.plotly_chart(an.gauge(an.group_avg(m, s["id"]), f"{lab(s['id'])} · {s['name']}", s["color"]),
                             use_container_width=True, config={"displayModeBar": False})

    st.markdown(f"### {UI['my_challenges']}")
    cols = st.columns(3)
    order = [pid for s in C.STATIONS for pid in s["challenges"]]
    for n, pid in enumerate(order):
        p, x = C.PROBLEMS[pid], stats[pid]
        with cols[n % 3], st.container(key=f"card_res_{pid}"):
            s = station_of(p["station"])
            cells = "".join(f'<div class="{r or ""}" style="padding:4px 0;font-size:14px">{i + 1}</div>' for i, r in enumerate(x["status"]))
            st.markdown(f'<span class="tag" style="background:{s["light"]};color:{s["color"]}">{s["name"]}</span>'
                        f'<h3 style="margin:6px 0 2px">{p["icon"]} {p["title"]}</h3>'
                        f'{stars_html(x["stars"])} <span class="tag gold">+{x["xp"]} {UI["xp"]}</span>'
                        + (f'<div class="palette" style="grid-template-columns:repeat({x["n"]},1fr)">{cells}</div>' if x["started"]
                           else f'<div class="note">{UI["not_started"]}</div>'), unsafe_allow_html=True)

    avg = {k: round(sum(an.mastery(n, ev)[k] for n in an.NAMES) / len(an.NAMES)) for k in an.INDICATORS}
    a, b = st.columns([1.4, 1])
    with a, st.container(key="card_ind"):
        st.markdown(f"### {UI['indicators12']}")
        st.plotly_chart(an.indicator_bars(m, C, avg), use_container_width=True, config={"displayModeBar": False})
    with b, st.container(key="card_err"):
        st.markdown(f"### {UI['err_types']}")
        st.markdown(f'<div class="note">{UI["err_sub"]}</div>', unsafe_allow_html=True)
        wrong = mine[mine["kind"] == "wrong"] if not mine.empty else mine
        if wrong.empty:
            st.caption(UI["no_err"])
        else:
            counts = wrong["code"].fillna("U").value_counts().to_dict()
            st.plotly_chart(an.error_bars(counts, C), use_container_width=True, config={"displayModeBar": False})
            st.markdown("".join(f'<span class="tag">{c} · {C.ERROR_GROUPS.get(c[0], "")}</span>' for c in counts),
                        unsafe_allow_html=True)

    with st.expander(f"📒 {UI['log']}"):
        st.markdown(f'<div class="note">{UI["log_sub"]}</div>', unsafe_allow_html=True)
        table = an.events_table(mine, C)
        if table.empty:
            st.caption(UI["no_log"])
        else:
            st.dataframe(table, hide_index=True, use_container_width=True)



# ===========================================================================
# THAM KHẢO: KHUNG NĂNG LỰC + MẠCH KIẾN THỨC
# ===========================================================================
_card_no = iter(range(10_000))


def card():
    """Một thẻ trắng bo góc (key duy nhất trong mỗi lần chạy)."""
    return st.container(key=f"card_auto_{next(_card_no)}")


SCHEMA_EXAMPLE = """{
  "id": "MATH_G8_xxx",
  "...": "every existing v3.1 field is kept",
  "competency_tags": {
    "primary": ["MM1.3", "MM2"],
    "secondary": ["TR2"],
    "modeling_phase": [1, 2],
    "context": "real_vietnam"
  },
  "solutions": [{
    "steps": [{
      "step_id": 1,
      "competency": "MM1.3",
      "error_code": "W",
      "tutoring_dialog": {
        "focus": "…", "probing": "Why did you choose…?", "connect": "…", "retry": "…"
      }
    }]
  }]
}"""



def page_framework():
    header(UI["fw_title"], UI["fw_sub"])
    t1, t2 = st.tabs([f"🧠 {UI['tab_comp']}", f"🗂️ {UI['tab_strands']}"])
    with t1:
        for g in ("TR", "PS", "MM"):
            comp = C.COMPETENCIES[g]
            st.markdown(f'<span class="tag {g}">{lab(g)}</span> **{comp["name"]}**', unsafe_allow_html=True)
            rows = [dict(zip(UI["fw_cols"], (lab(k), d, cam, mp, pisa))) for k, d, cam, mp, pisa in comp["indicators"]]
            st.dataframe(rows, hide_index=True, use_container_width=True)
        st.info(UI["fw_mm_note"])
        a, b = st.columns([1, 1.2])
        with a, card():
            st.markdown("### " + UI["coverage"])
            st.markdown(f'<div class="note">{UI["coverage_sub"]}</div>', unsafe_allow_html=True)
            st.plotly_chart(an.coverage_pie(C), use_container_width=True, config={"displayModeBar": False})
            st.caption(UI["coverage_note"])
        with b, card():
            st.markdown("### " + UI["schema"])
            st.markdown(f'<div class="note">{UI["schema_sub"]}</div>', unsafe_allow_html=True)
            st.code(SCHEMA_EXAMPLE, language="json")
    with t2:
        st.markdown(f'<div class="sub">{UI["strands_sub"]}</div>', unsafe_allow_html=True)
        now = an.topic_today(C, events())
        for s in C.STRANDS:
            st.markdown(f'### <span style="color:{s["color"]}">●</span> {s["name"]}', unsafe_allow_html=True)
            cols = st.columns(2)
            for n, t in enumerate(s["topics"]):
                with cols[n % 2], card():
                    bank = (f'<span class="tag">{t["bank"]} {UI["in_bank"]}</span>' if t["bank"]
                            else f'<span class="tag gold">{UI["bank_empty"]}</span>')
                    st.markdown(f"**{t['name']}** <span class='tag'>{t['chapter']}</span>{bank}", unsafe_allow_html=True)
                    st.markdown("\n".join(f"- {o}" for o in t["outcomes"]))
                    st.progress(now[t["id"]] / 100, text=f"{UI['mastery']}: {now[t['id']]}")
        st.markdown(f'<div class="note">{UI["strands_note"]}</div>', unsafe_allow_html=True)


# ===========================================================================
# GIÁO VIÊN
# ===========================================================================
def class_mastery():
    ev = events()
    return {n: an.mastery(n, ev) for n in an.NAMES}, ev


def page_class():
    header(UI["class_title"], UI["class_sub"])
    allm, ev = class_mastery()
    c = st.columns(4)
    c[0].metric(UI["students"], len(an.NAMES))
    for col, g in zip(c[1:], ("TR", "PS", "MM")):
        col.metric(f"{lab(g)}, {UI['class_average']}", round(sum(an.group_avg(m, g) for m in allm.values()) / len(allm)))
    a, b = st.columns([1.6, 1])
    with a, card():
        st.markdown("### " + UI["heatmap"])
        st.plotly_chart(an.heatmap(allm, C), use_container_width=True, config={"displayModeBar": False})
    with b:
        with card():
            st.markdown("### " + UI["alerts"])
            avg = {k: sum(m[k] for m in allm.values()) / len(allm) for k in an.INDICATORS}
            k = min(avg, key=avg.get)
            st.error(UI["alert_class"].format(k=lab(k), s=C.SHORT[k], v=round(avg[k])), icon=":material/groups:")
            weak = sorted(allm.items(), key=lambda kv: an.group_avg(kv[1], "MM"))[:3]
            for n, m in weak:
                v = an.group_avg(m, "MM")
                st.warning(f"**{UI['alert_student'].format(n=n, v=v)}**  \n"
                           f"{UI['alert_student_sub'].format(lvl=UI['levels'][an.level_index(v)])}", icon=":material/person_alert:")
        with card():
            st.markdown("### " + UI["common_err"])
            st.markdown(f'<div class="note">{UI["common_err_sub"]}</div>', unsafe_allow_html=True)
            counts = dict(an.CLASS_ERRORS)
            if not ev.empty:
                for code in ev[ev["kind"] == "wrong"]["code"].fillna("U"):
                    counts[code] = counts.get(code, 0) + 1
            st.plotly_chart(an.error_bars(counts, C), use_container_width=True, config={"displayModeBar": False})
    st.markdown(f'<div class="note">{UI["class_note"]}</div>', unsafe_allow_html=True)


def page_student():
    header(UI["stu_title"], UI["stu_sub"])
    allm, ev = class_mastery()
    n = st.selectbox(UI["choose_student"], an.NAMES)
    m = allm[n]
    avg = {k: round(sum(x[k] for x in allm.values()) / len(allm)) for k in an.INDICATORS}
    a, b = st.columns([1.2, 1])
    with a, card():
        st.plotly_chart(an.radar(m, C, avg, UI["class_avg"]), use_container_width=True, config={"displayModeBar": False})
    with b:
        order = sorted(m, key=m.get)
        with card():
            st.markdown(f"**{UI['strongest']}**")
            for k in order[::-1][:3]:
                st.markdown(f'<span class="tag {k[:2]}">{lab(k)}</span> {C.SHORT[k]} · **{m[k]}**', unsafe_allow_html=True)
            st.markdown(f"**{UI['needs_support']}**")
            for k in order[:3]:
                st.markdown(f'<span class="tag {k[:2]}">{lab(k)}</span> {C.SHORT[k]} · **{m[k]}**', unsafe_allow_html=True)
        with card():
            st.markdown(f"**{UI['suggest']}**")
            st.markdown(f'<div class="note">{UI["suggest_sub"]}</div>', unsafe_allow_html=True)
            weak = set(order[:3])
            picks = sorted(C.BANK, key=lambda bk: -len(weak & set(bk["competencies"])))[:3]
            assigned = set(storage.get_assignments(n)["problem_id"])
            for bk in picks:
                x, y = st.columns([3, 1])
                x.markdown(f"{bk['title']}  \n{tags(bk['competencies'])}", unsafe_allow_html=True)
                done = bk["id"] in assigned
                if y.button(UI["assigned_ok"] if done else UI["assign"], key=f"sg_{n}_{bk['id']}", disabled=done):
                    storage.assign(n, bk["id"], UI["assign_note"])
                    st.rerun()

    with card():
        st.markdown("### " + UI["exchanges"])
        st.markdown(f'<div class="note">{UI["exchanges_sub"]}</div>', unsafe_allow_html=True)
        rows = []
        if n == ME and not ev.empty:
            r = ev[(ev["student"] == ME) & (ev["kind"].isin(["reason", "diagnosis"]))]
            rows = [(x["problem_id"], x["step"], x["code"], x["text"]) for _, x in r.iterrows()]
        rows += C.SAMPLE_REASONS.get(n, [])
        if not rows:
            st.caption(UI["no_log"])
        for pid, step, code, text in rows:
            q = C.PROBLEMS[pid]["steps"][int(step) - 1]
            with st.chat_message("user", avatar=":material/person:"):
                st.markdown(f"**{C.PROBLEMS[pid]['title']} · {UI['col_step']} {step}** "
                            f'<span class="tag">{code or ""}</span><span class="tag {q["competency"][:2]}">{lab(q["competency"])}</span>  \n'
                            f"“{html.escape(str(text))}”", unsafe_allow_html=True)


def page_assess():
    header(UI["assess_title"], UI["assess_sub"])
    allm, _ = class_mastery()
    avg = {k: sum(m[k] for m in allm.values()) / len(allm) for k in an.INDICATORS}
    gap = {k: max(1.0, 80 - v) for k, v in avg.items()}
    total = sum(gap.values())
    share = {k: gap[k] / total for k in an.INDICATORS}
    # Chia 10 câu theo tỉ trọng (phương pháp số dư lớn nhất)
    raw = {k: share[k] * 10 for k in an.INDICATORS}
    q = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: -(raw[k] - q[k]))[: 10 - sum(q.values())]:
        q[k] += 1

    a, b = st.columns([1, 1.3])
    with a, card():
        st.markdown("### " + UI["share_q"])
        ks = sorted(an.INDICATORS, key=lambda k: -share[k])
        fig = go.Figure(go.Bar(x=[round(share[k] * 100) for k in ks], y=[lab(k) for k in ks], orientation="h",
                               marker_color=[an.GROUP_COLOR[k[:2]] for k in ks],
                               text=[f"{round(share[k] * 100)}%" for k in ks], textposition="outside"))
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(an._layout(fig, 420, showlegend=False), use_container_width=True, config={"displayModeBar": False})
    with b, card():
        st.markdown("### " + UI["quiz"])
        qt = {"MM": UI["qt_mm"], "TR": UI["qt_tr"], "PS": UI["qt_ps"]}
        rows = [{UI["col_indicator"]: f"{lab(k)} · {C.SHORT[k]}", UI["col_avg"]: round(avg[k]),
                 UI["col_q"]: q[k], UI["col_type"]: qt[k[:2]]}
                for k in sorted(an.INDICATORS, key=lambda k: -q[k]) if q[k] > 0]
        st.dataframe(rows, hide_index=True, use_container_width=True)

    with card():
        st.markdown("### " + UI["groups"])
        cols = st.columns(3)
        bands = [lambda v: v < 40, lambda v: 40 <= v < 60, lambda v: v >= 60]
        for col, name, f in zip(cols, UI["g_names"], bands):
            ns = [n for n, m in allm.items() if f(an.group_avg(m, "MM"))]
            col.markdown(f"**{name}** <span class='tag'>{len(ns)}</span>", unsafe_allow_html=True)
            col.markdown("\n".join(f"- {x}" for x in ns) or "–")


def page_bank():
    header(UI["bank_title"], UI["bank_sub"])
    f = st.columns(3)
    strand_opts = [UI["all_strands"]] + [s["name"] for s in C.STRANDS]
    comp_opts = [UI["all_comp"]] + [f"{lab(g)} · {C.COMPETENCIES[g]['name']}" for g in ("TR", "PS", "MM")]
    lvl_opts = [UI["all_levels"], "L1", "L2", "L3", "L4"]
    fs = f[0].selectbox(UI["f_strand"], strand_opts)
    fc = f[1].selectbox(UI["f_comp"], comp_opts)
    fl = f[2].selectbox(UI["f_level"], lvl_opts)
    topic_strand = {t["id"]: s["name"] for s in C.STRANDS for t in s["topics"]}
    groups = ["TR", "PS", "MM"]
    items = [b for b in C.BANK
             if (fs == strand_opts[0] or topic_strand[b["topic"]] == fs)
             and (fc == comp_opts[0] or any(k.startswith(groups[comp_opts.index(fc) - 1]) for k in b["competencies"]))
             and (fl == lvl_opts[0] or b["level"] == fl)]
    if not items:
        st.info(UI["no_match"])
    assigned = set(storage.get_assignments(ME)["problem_id"])
    cols = st.columns(2)
    for n, b in enumerate(items):
        with cols[n % 2], card():
            icon = C.PROBLEMS[b["id"]]["icon"] + " " if b["id"] in C.PROBLEMS else ""
            st.markdown(f"**{icon}{b['title']}**")
            st.markdown(f'<span class="tag">{topic_name(b["topic"])}</span><span class="tag">{b["level"]}</span>'
                        f'<span class="tag">{b["context"]}</span><br>{tags(b["competencies"])}', unsafe_allow_html=True)
            if b.get("has_tutor"):
                done = b["id"] in assigned
                if st.button(UI["assigned_ok"] if done else UI["assign_an"], key=f"as_{b['id']}",
                             disabled=done, icon=":material/assignment_add:"):
                    storage.assign(ME, b["id"], UI["assign_note_bank"])
                    st.rerun()
            else:
                st.caption(UI["coming"])
    st.markdown(f'<div class="note">{UI["bank_note"]}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Điều hướng (thanh menu trên cùng)
# ---------------------------------------------------------------------------
PAGES = {
    "map": st.Page(page_map, title=UI["p_map"], icon="🗺️", default=True),
    "results": st.Page(page_results, title=UI["p_results"], icon="📊", url_path="results"),
    "class": st.Page(page_class, title=UI["p_class"], icon="👩‍🏫", url_path="class"),
    "student": st.Page(page_student, title=UI["p_student"], icon="🧑‍🎓", url_path="student"),
    "assess": st.Page(page_assess, title=UI["p_assess"], icon="📝", url_path="assess"),
    "bank": st.Page(page_bank, title=UI["p_bank"], icon="📚", url_path="bank"),
    "framework": st.Page(page_framework, title=UI["p_framework"], icon="🧩", url_path="framework"),
}
order = ["map", "results"] + (["class", "student", "assess", "bank"] if TEACHER else []) + ["framework"]
st.navigation([PAGES[k] for k in order], position="top").run()

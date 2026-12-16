"""
analytics.py — Biến nhật kí học tập thành số liệu và biểu đồ (pandas + plotly).

- Lớp 8A1 mẫu (12 HS) được sinh cố định bằng seed = 7 để lần nào chạy cũng giống nhau.
- Riêng HS "Nguyễn Minh An" thay đổi theo những gì người dùng làm ở vai trò Học sinh:
  mỗi sự kiện trong nhật kí làm tăng/giảm mức thành thạo của chỉ báo năng lực gắn với bước đó.
"""

import random

import pandas as pd
import plotly.graph_objects as go

NAMES = ["Nguyễn Minh An", "Trần Gia Bảo", "Lê Khánh Chi", "Phạm Đức Duy", "Vũ Hà My", "Đỗ Quang Huy",
         "Hoàng Mai Linh", "Bùi Tuấn Kiệt", "Ngô Phương Thảo", "Đặng Nhật Nam", "Phan Thu Trang", "Lý Hoàng Long"]
ME = NAMES[0]
INDICATORS = ["TR1", "TR2", "TR3", "PS1", "PS2", "PS3", "PS4", "MM1.1", "MM1.2", "MM1.3", "MM2", "MM3"]
GROUP_COLOR = {"TR": "#7c3aed", "PS": "#2453e6", "MM": "#e5304f"}
WEEKS = ["W1", "W2", "W3", "W4", "W5", "W6"]

# Mức thay đổi thành thạo theo từng loại sự kiện
DELTA_FIRST_TRY = 5    # đúng ngay lần đầu
DELTA_FIXED = 2        # đúng sau khi tự sửa
DELTA_WRONG = -2       # mỗi lần sai
DELTA_REVEAL = -3      # phải xem lời giải bước

FONT = dict(family="Be Vietnam Pro, sans-serif", size=13, color="#1f2937")


def _clip(v):
    return max(0, min(100, round(v)))


def _sample_class():
    """Sinh điểm nền (0–100) của 12 HS ở 12 chỉ báo. Mô hình hóa thấp hơn, MM3 thấp nhất."""
    rng = random.Random(7)
    base = {}
    for name in NAMES:
        lvl = 38 + rng.random() * 40
        row = {}
        for k in INDICATORS:
            v = lvl + (rng.random() - 0.5) * 30
            if k.startswith("MM"):
                v -= 8 + (10 if k == "MM3" else 0) + (6 if k == "MM1.2" else 0)
            if k == "TR3":
                v -= 6
            row[k] = max(12, min(96, round(v)))
        base[name] = row
    base[ME] = {"TR1": 64, "TR2": 55, "TR3": 48, "PS1": 70, "PS2": 58, "PS3": 72, "PS4": 46,
                "MM1.1": 61, "MM1.2": 44, "MM1.3": 50, "MM2": 68, "MM3": 35}
    return base


BASE = _sample_class()
CLASS_ERRORS = {"F6": 14, "P3": 11, "W": 9, "C18": 6, "P16": 5, "W8": 4, "F8": 3, "P1": 6}


def topic_history(content):
    """Lịch sử 6 tuần (mẫu) của An theo từng chủ đề."""
    hist = {}
    for s in content.STRANDS:
        for j, t in enumerate(s["topics"]):
            v, row = 30 + (j * 13) % 25, []
            for i in range(len(WEEKS)):
                v = min(92, v + 3 + (i * 7 + j * 3) % 9)
                row.append(round(v))
            hist[t["id"]] = row
    return hist


def _event_delta(row):
    if row["kind"] == "correct":
        return DELTA_FIRST_TRY if row["attempt"] == 1 else DELTA_FIXED
    if row["kind"] == "wrong":
        return DELTA_WRONG
    if row["kind"] == "reveal":
        return DELTA_REVEAL
    return 0


def mastery(name, events):
    """Mức thành thạo 12 chỉ báo của một HS = điểm nền + thay đổi từ nhật kí (chỉ với An)."""
    m = dict(BASE[name])
    if name != ME or events is None or events.empty:
        return m
    for _, r in events[events["student"] == ME].iterrows():
        d = _event_delta(r)
        if not d:
            continue
        for k in (r["competency"], r["competency2"]):
            if k in m:
                m[k] = _clip(m[k] + d)
    return m


def group_avg(m, g):
    vals = [v for k, v in m.items() if k.startswith(g)]
    return round(sum(vals) / len(vals))


def first_try_rate(events):
    """Tỉ lệ bước đúng ngay lần đầu (%) của An. None nếu chưa làm bước nào."""
    if events is None or events.empty:
        return None
    ev = events[(events["student"] == ME) & (events["kind"] == "correct")]
    if ev.empty:
        return None
    return round(100 * (ev["attempt"] == 1).mean())


def topic_today(content, events):
    """Mức hiện tại của An theo chủ đề: tuần cuối + thay đổi từ các bài đã làm hôm nay."""
    hist = topic_history(content)
    now = {k: v[-1] for k, v in hist.items()}
    if events is not None and not events.empty:
        for _, r in events[events["student"] == ME].iterrows():
            t = content.PROBLEMS.get(r["problem_id"], {}).get("topic")
            if t in now:
                now[t] = _clip(now[t] + _event_delta(r) / 2)
    return now


def level_index(v):
    """0: cần can thiệp, 1: cần hỗ trợ, 2: đang phát triển, 3: thành thạo."""
    return 0 if v < 40 else 1 if v < 55 else 2 if v < 70 else 3


def heat_color(v):
    """Màu nền ô bản đồ nhiệt: đỏ (thấp) -> xanh (cao)."""
    hue = round(v * 1.25)
    return f"hsla({hue}, 75%, 50%, 0.32)"


def label(code, content):
    return content.CODE_LABEL.get(code, code)


# ---------------------------------------------------------------------------
# Biểu đồ plotly
# ---------------------------------------------------------------------------
def _layout(fig, height=320, **kw):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), font=FONT,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.15), **kw)
    return fig


def radar(m, content, compare=None, compare_name=""):
    """Biểu đồ radar 12 chỉ báo."""
    theta = [label(k, content) for k in INDICATORS] + [label(INDICATORS[0], content)]
    fig = go.Figure()
    if compare:
        fig.add_trace(go.Scatterpolar(r=[compare[k] for k in INDICATORS] + [compare[INDICATORS[0]]],
                                      theta=theta, name=compare_name, line=dict(color="#9ca3af", dash="dot")))
    fig.add_trace(go.Scatterpolar(r=[m[k] for k in INDICATORS] + [m[INDICATORS[0]]], theta=theta,
                                  fill="toself", name=content.UI["your_mastery"],
                                  line=dict(color="#e5304f"), fillcolor="rgba(229,48,79,0.18)"))
    fig.update_polars(radialaxis=dict(range=[0, 100], tickfont=dict(size=10)), bgcolor="rgba(0,0,0,0)")
    return _layout(fig, 360, showlegend=bool(compare))


def indicator_bars(m, content, avg=None):
    """Cột ngang 12 chỉ báo, tô màu theo năng lực."""
    ks = list(reversed(INDICATORS))
    fig = go.Figure(go.Bar(
        x=[m[k] for k in ks], y=[f"{label(k, content)} · {content.SHORT[k]}" for k in ks], orientation="h",
        marker_color=[GROUP_COLOR[k[:2]] for k in ks], text=[m[k] for k in ks], textposition="outside",
        name=content.UI["your_mastery"]))
    if avg:
        fig.add_trace(go.Scatter(x=[avg[k] for k in ks], y=[f"{label(k, content)} · {content.SHORT[k]}" for k in ks],
                                 mode="markers", marker=dict(symbol="line-ns-open", size=16, color="#111827"),
                                 name=content.UI["class_avg"]))
    fig.update_xaxes(range=[0, 110], showgrid=True, gridcolor="#eef0f4")
    return _layout(fig, 420, showlegend=bool(avg))


def topic_line(content, topic_id, now_value):
    """Đường tiến bộ 6 tuần + hôm nay của An ở một chủ đề, so với trung bình lớp."""
    hist = topic_history(content)[topic_id]
    x = WEEKS + [content.UI["today"]]
    mine = hist + [now_value]
    cls = [round(40 + i * 2.2 + (len(topic_id) % 4) * 2) for i in range(len(x))]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=cls, name=content.UI["class_avg"], mode="lines",
                             line=dict(color="#9ca3af", dash="dot")))
    fig.add_trace(go.Scatter(x=x, y=mine, name=content.UI["your_mastery"], mode="lines+markers",
                             line=dict(color="#2453e6", width=3)))
    fig.update_yaxes(range=[0, 100], gridcolor="#eef0f4")
    return _layout(fig, 300)


def error_bars(counts, content):
    """Cột số lần mắc từng mã lỗi."""
    items = sorted(counts.items(), key=lambda kv: -kv[1])
    fig = go.Figure(go.Bar(x=[k for k, _ in items], y=[v for _, v in items], marker_color="#e5304f",
                           text=[v for _, v in items], textposition="outside",
                           hovertext=[content.ERROR_GROUPS.get(k[0], "") for k, _ in items]))
    fig.update_yaxes(gridcolor="#eef0f4", tickformat="d", rangemode="tozero")
    return _layout(fig, 280, showlegend=False)


def heatmap(all_m, content):
    """Bản đồ nhiệt HS × chỉ báo (đỏ: yếu, xanh: vững)."""
    names = list(all_m.keys())
    z = [[all_m[n][k] for k in INDICATORS] for n in names]
    fig = go.Figure(go.Heatmap(
        z=z, x=[label(k, content) for k in INDICATORS], y=names, zmin=0, zmax=100,
        colorscale=[[0, "#f87171"], [0.45, "#fbbf24"], [0.7, "#a3e635"], [1, "#22c55e"]],
        text=z, texttemplate="%{text}", textfont=dict(size=11), xgap=2, ygap=2,
        colorbar=dict(thickness=10)))
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, 460)


def flood_chart(content):
    """Mực nước trạm Long Biên 11/9/2024: mô hình, số đo thực, mô hình cập nhật, mức báo động 3."""
    ui = content.UI
    hours = list(range(11, 19))
    model = [11.10 + 0.08 * (h - 11) for h in hours]
    updated = [11.10 + 0.02 * (h - 11) for h in hours]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hours, y=model, name=ui["s_model"], mode="lines", line=dict(color="#e5304f", width=3)))
    fig.add_trace(go.Scatter(x=hours, y=updated, name=ui["s_updated"], mode="lines", line=dict(color="#2453e6", dash="dash")))
    fig.add_trace(go.Scatter(x=[11, 17], y=[11.10, 11.22], name=ui["s_measured"], mode="markers+text",
                             marker=dict(size=11, color="#111827"), text=["11.10", "11.22"] if content.LANG == "en" else ["11,10", "11,22"],
                             textposition="bottom right"))
    fig.add_trace(go.Scatter(x=[16], y=[11.50], name=ui["s_hit"], mode="markers", marker=dict(size=12, color="#e5304f", symbol="diamond")))
    fig.add_hline(y=11.50, line=dict(color="#d98a00", dash="dot"), annotation_text=ui["s_alert"], annotation_position="top left")
    fig.update_xaxes(tickvals=hours, ticktext=[f"{h}h" for h in hours], gridcolor="#eef0f4")
    fig.update_yaxes(title="m", range=[11.0, 11.8], gridcolor="#eef0f4")
    return _layout(fig, 360)


def coverage_pie(content):
    """Ước tính độ phủ năng lực của kho 329 bài (phân loại sơ bộ theo luật)."""
    fig = go.Figure(go.Pie(labels=content.UI["cov_labels"], values=[237, 78, 14], hole=0.55,
                           marker=dict(colors=["#2453e6", "#e5304f", "#7c3aed"]), sort=False))
    return _layout(fig, 300)


def events_table(events, content, limit=30):
    """Bảng nhật kí dễ đọc cho giao diện."""
    if events is None or events.empty:
        return pd.DataFrame()
    ui = content.UI
    df = events.sort_values("id", ascending=False).head(limit).copy()
    df[ui["col_when"]] = df["ts"].str.replace("T", " ").str[5:16]
    df[ui["col_problem"]] = df["problem_id"].map(lambda p: content.PROBLEMS.get(p, {}).get("title", p))
    df[ui["col_step"]] = df["step"]
    df[ui["col_event"]] = df["kind"].map(ui["ev"])
    df[ui["col_ind"]] = df["competency"].map(lambda k: label(k, content))

    def detail(r):
        parts = [str(x) for x in (r["answer"], r["code"], r["text"]) if x is not None and str(x) not in ("", "nan", "None")]
        return " · ".join(parts)

    df[ui["col_detail"]] = df.apply(detail, axis=1)
    return df[[ui["col_when"], ui["col_problem"], ui["col_step"], ui["col_event"], ui["col_ind"], ui["col_detail"]]]


# ---------------------------------------------------------------------------
# Kết quả từng thử thách (cho bản đồ và trang Kết quả)
# ---------------------------------------------------------------------------
XP_FIRST, XP_FIXED, XP_REVIEW = 10, 5, 2


def challenge_stats(events, content):
    """Với mỗi thử thách: trạng thái từng bước, đã xong chưa, số sao (0–3), điểm XP.
    Trạng thái bước: 'first' (đúng ngay), 'fixed' (tự sửa được), 'review' (phải xem lời giải), None (chưa làm)."""
    stats = {}
    mine = events[events["student"] == ME] if events is not None and not events.empty else None
    for pid, p in content.PROBLEMS.items():
        n = len(p["steps"])
        status = [None] * n
        if mine is not None:
            ev = mine[mine["problem_id"] == pid]
            for k in range(1, n + 1):
                sub = ev[ev["step"] == k]
                if ((sub["kind"] == "correct") & (sub["attempt"] == 1)).any():
                    status[k - 1] = "first"
                elif (sub["kind"] == "correct").any():
                    status[k - 1] = "fixed"
                elif (sub["kind"] == "reveal").any():
                    status[k - 1] = "review"
        firsts = status.count("first")
        done = all(status)
        stars = 0 if not done else 3 if firsts / n >= 0.8 else 2 if firsts / n >= 0.5 else 1
        xp = XP_FIRST * firsts + XP_FIXED * status.count("fixed") + XP_REVIEW * status.count("review")
        stats[pid] = {"n": n, "status": status, "done": done, "stars": stars, "xp": xp,
                      "started": any(status), "steps_done": n - status.count(None)}
    return stats


def gauge(value, title, color):
    """Đồng hồ đo mức thành thạo 0–100 của một năng lực."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value, number=dict(font=dict(size=40, color=color)),
        title=dict(text=title, font=dict(size=15)),
        gauge=dict(axis=dict(range=[0, 100], tickwidth=0, showticklabels=False), bar=dict(color=color, thickness=0.75),
                   bgcolor="#f1f5f9", borderwidth=0,
                   steps=[dict(range=[0, 40], color="#fee2e2"), dict(range=[40, 70], color="#fef9c3"), dict(range=[70, 100], color="#dcfce7")])))
    _layout(fig, 230)
    fig.update_layout(margin=dict(l=28, r=28, t=50, b=10))
    return fig

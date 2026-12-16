"""
quest_map.py — Vẽ bản đồ thử thách bằng SVG (tự vẽ bằng code, không dùng ảnh ngoài).

Ba hòn đảo = ba trạm năng lực:
  1. Hải đăng Lập luận (TR)   2. Đỉnh Giải quyết vấn đề (PS)   3. Bến Mô hình hóa (MM)
Đảo nhỏ góc phải là "Tháp kết quả". Mỗi trạm có ghim số thứ tự và số thử thách đã xong.
"""

from html import escape

# Vị trí (x, y) của mỗi trạm trên khung 1000 × 520
POS = {"TR": (215, 330), "PS": (500, 200), "MM": (790, 345)}


def _island(x, y, rx, ry):
    """Một hòn đảo: viền cát, bãi cỏ, vài cây xanh."""
    trees = "".join(
        f'<circle cx="{x + dx}" cy="{y + dy}" r="{r}" fill="{c}"/>'
        for dx, dy, r, c in [(-rx * .62, -8, 15, "#22c55e"), (-rx * .48, 6, 12, "#16a34a"),
                              (rx * .55, -4, 14, "#22c55e"), (rx * .66, 10, 11, "#16a34a"),
                              (rx * .2, ry * .45, 10, "#15803d"), (-rx * .25, ry * .4, 9, "#22c55e")])
    return (f'<ellipse cx="{x}" cy="{y + 10}" rx="{rx + 14}" ry="{ry + 12}" fill="#7dd3fc" opacity=".55"/>'
            f'<ellipse cx="{x}" cy="{y + 6}" rx="{rx}" ry="{ry}" fill="#fde68a"/>'
            f'<ellipse cx="{x}" cy="{y - 2}" rx="{rx - 14}" ry="{ry - 14}" fill="#86efac"/>{trees}')


def _lighthouse(x, y):
    return (f'<polygon points="{x - 70},{y - 112} {x - 8},{y - 98} {x - 8},{y - 88}" fill="#fde047" opacity=".75"/>'
            f'<polygon points="{x + 70},{y - 112} {x + 8},{y - 98} {x + 8},{y - 88}" fill="#fde047" opacity=".75"/>'
            f'<polygon points="{x - 18},{y + 10} {x + 18},{y + 10} {x + 11},{y - 80} {x - 11},{y - 80}" fill="#fff"/>'
            f'<polygon points="{x - 16},{y - 10} {x + 16},{y - 10} {x + 14},{y - 30} {x - 14},{y - 30}" fill="#ef4444"/>'
            f'<polygon points="{x - 13},{y - 48} {x + 13},{y - 48} {x + 12},{y - 64} {x - 12},{y - 64}" fill="#ef4444"/>'
            f'<rect x="{x - 12}" y="{y - 100}" width="24" height="20" rx="3" fill="#fde047" stroke="#7c3aed" stroke-width="3"/>'
            f'<polygon points="{x - 16},{y - 100} {x + 16},{y - 100} {x},{y - 118}" fill="#7c3aed"/>')


def _mountain(x, y):
    return (f'<polygon points="{x - 95},{y + 15} {x - 20},{y - 95} {x + 50},{y + 15}" fill="#a8a29e"/>'
            f'<polygon points="{x - 30},{y + 15} {x + 35},{y - 70} {x + 100},{y + 15}" fill="#78716c"/>'
            f'<polygon points="{x - 20},{y - 95} {x - 40},{y - 66} {x - 28},{y - 70} {x - 20},{y - 60} {x - 10},{y - 72} {x + 1},{y - 64}" fill="#fff"/>'
            f'<line x1="{x - 20}" y1="{y - 95}" x2="{x - 20}" y2="{y - 128}" stroke="#334155" stroke-width="3"/>'
            f'<polygon points="{x - 20},{y - 128} {x + 6},{y - 120} {x - 20},{y - 112}" fill="#0ea5e9"/>')


def _harbor(x, y):
    return (f'<rect x="{x - 60}" y="{y - 40}" width="52" height="40" fill="#fef3c7" stroke="#b45309" stroke-width="2"/>'
            f'<polygon points="{x - 66},{y - 40} {x - 34},{y - 66} {x - 2},{y - 40}" fill="#f97316"/>'
            f'<rect x="{x - 42}" y="{y - 22}" width="14" height="22" fill="#b45309"/>'
            f'<rect x="{x + 5}" y="{y - 6}" width="70" height="8" fill="#a16207"/>'
            f'<path d="M{x + 40},{y + 26} q30,-2 46,-18 h-92 q16,16 46,18z" fill="#dc2626"/>'
            f'<line x1="{x + 40}" y1="{y + 8}" x2="{x + 40}" y2="{y - 52}" stroke="#334155" stroke-width="3"/>'
            f'<polygon points="{x + 42},{y - 50} {x + 80},{y + 2} {x + 42},{y + 2}" fill="#fb923c"/>'
            f'<polygon points="{x + 38},{y - 44} {x + 10},{y + 2} {x + 38},{y + 2}" fill="#fff7ed"/>')


def _trophy(x, y):
    return (f'<path d="M{x - 18},{y - 46} h36 v14 a18,18 0 0 1 -36,0z" fill="#facc15" stroke="#ca8a04" stroke-width="2"/>'
            f'<path d="M{x - 18},{y - 42} h-9 a9,9 0 0 0 9,14 M{x + 18},{y - 42} h9 a9,9 0 0 1 -9,14" fill="none" stroke="#ca8a04" stroke-width="3"/>'
            f'<rect x="{x - 4}" y="{y - 16}" width="8" height="10" fill="#ca8a04"/>'
            f'<rect x="{x - 14}" y="{y - 6}" width="28" height="7" rx="2" fill="#ca8a04"/>')


def _pin(x, y, num, color, label, progress, lx, ly):
    """Ghim số thứ tự + nhãn tên trạm + tiến độ."""
    w = max(190, 12.5 * len(label) + 34)
    return (f'<g>'
            f'<path d="M{x},{y + 22} l-11,-16 h22z" fill="{color}"/>'
            f'<circle cx="{x}" cy="{y}" r="25" fill="{color}" stroke="#fff" stroke-width="5"/>'
            f'<text x="{x}" y="{y + 9}" text-anchor="middle" font-size="25" font-weight="800" fill="#fff">{num}</text>'
            f'</g>'
            f'<g transform="translate({lx - w / 2},{ly})">'
            f'<rect width="{w}" height="54" rx="14" fill="#fff" stroke="{color}" stroke-width="3"/>'
            f'<text x="{w / 2}" y="22" text-anchor="middle" font-size="19" font-weight="800" fill="#0f172a">{escape(label)}</text>'
            f'<text x="{w / 2}" y="44" text-anchor="middle" font-size="15" font-weight="800" fill="{color}">{escape(progress)}</text>'
            f'</g>')


def map_svg(content, stats, title):
    """Trả về chuỗi HTML chứa bản đồ SVG. stats: kết quả từng thử thách (analytics.challenge_stats)."""
    ui = content.UI
    parts = [
        '<svg viewBox="0 0 1000 540" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block;'
        'font-family:Nunito,sans-serif;border-radius:26px;box-shadow:0 10px 30px rgba(14,116,144,.18)">',
        '<defs><linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7dd3fc"/>'
        '<stop offset="1" stop-color="#0ea5e9"/></linearGradient></defs>',
        '<rect width="1000" height="540" rx="26" fill="url(#sea)"/>',
    ]
    # Sóng và mây trang trí
    for wx, wy in [(60, 160), (380, 420), (640, 470), (930, 280), (330, 110), (660, 130)]:
        parts.append(f'<path d="M{wx},{wy} q10,-8 20,0 t20,0" stroke="#fff" stroke-width="3" fill="none" opacity=".6"/>')
    for cx, cy, sc in [(300, 75, .9), (700, 52, .8)]:
        parts.append(f'<g transform="translate({cx},{cy}) scale({sc})" fill="#fff" opacity=".95">'
                     '<circle r="22"/><circle cx="26" cy="-8" r="26"/><circle cx="54" cy="2" r="20"/><rect x="0" y="0" width="56" height="20" rx="10"/></g>')
    parts.append('<circle cx="950" cy="40" r="60" fill="#fde047" opacity=".85"/>')
    # Đường đi giữa các trạm
    parts.append('<path d="M70,500 Q140,430 215,372 Q340,250 500,238 Q660,250 790,390 M790,390 Q900,300 880,150" '
                 'stroke="#fef3c7" stroke-width="9" stroke-dasharray="2 16" stroke-linecap="round" fill="none"/>')
    # Đảo và cột mốc
    parts.append(_island(215, 345, 140, 70) + _lighthouse(215, 330))
    parts.append(_island(500, 215, 160, 72) + _mountain(500, 205))
    parts.append(_island(790, 360, 150, 72) + _harbor(790, 352))
    parts.append(_island(880, 150, 70, 38) + _trophy(880, 150))
    parts.append(f'<rect x="{880 - 9 * len(ui["p_results"]) / 2 - 14}" y="194" width="{9 * len(ui["p_results"]) + 28}" height="28" rx="14" fill="#fff"/>'
                 f'<text x="880" y="214" text-anchor="middle" font-size="16" font-weight="800" fill="#1e3a8a">{escape(ui["p_results"])}</text>')
    # Ghim trạm
    for n, s in enumerate(content.STATIONS, start=1):
        x, y = POS[s["id"]]
        done = sum(1 for pid in s["challenges"] if stats[pid]["done"])
        stars = sum(stats[pid]["stars"] for pid in s["challenges"])
        prog = f'{ui["done_n"].format(d=done, n=len(s["challenges"]))} · ★ {stars}'
        dx = -125 if s["id"] == "MM" else 75   # ghim trạm 3 đặt bên trái để không che Tháp kết quả
        parts.append(_pin(x + dx, y - 100, n, s["color"], s["name"], prog, x, y + 78))
    # Tiêu đề
    parts.append(f'<rect x="24" y="22" width="{26 + 15 * len(title)}" height="50" rx="25" fill="#fff"/>'
                 f'<text x="{37 + 7.5 * len(title)}" y="55" text-anchor="middle" font-size="24" font-weight="800" fill="#1e293b">{escape(title)}</text>')
    parts.append("</svg>")
    return "".join(parts)

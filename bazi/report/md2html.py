"""极简 Markdown → HTML（只覆盖报告用到的语法：标题、表格、列表、粗体、引用、分隔线）。"""
from __future__ import annotations

import html
import re


BAR_CHARS = set("█▓▒░")


def _cell(c: str) -> str:
    """表格单元格：若只含走势条字符，上色。"""
    if c and set(c) <= BAR_CHARS and len(c) >= 1:
        n = len(c)
        cls = "bar5" if n >= 5 else "bar4" if n == 4 else "bar3" if n == 3 else "bar2" if n == 2 else "bar1"
        return f'<span class="bar {cls}">{c}</span>'
    return _inline(c)


def _inline(t: str) -> str:
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t


def convert(md: str) -> str:
    lines = md.split("\n")
    out: list[str] = []
    i = 0
    in_list = False
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()

        # 代码块（围栏 ```）
        if s.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(html.escape(lines[i]))
                i += 1
            if i < len(lines):
                i += 1
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<pre><code>" + "\n".join(code_lines) + "</code></pre>")
            continue

        # 表格
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-:\s|]+\|$", lines[i + 1].strip()):
            head = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = ["<table><thead><tr>"]
            t += [f"<th>{_inline(c)}</th>" for c in head]
            t += ["</tr></thead><tbody>"]
            for r in rows:
                t.append("<tr>" + "".join(f"<td>{_cell(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
            continue

        if s.startswith("#"):
            lvl = len(s) - len(s.lstrip("#"))
            out.append(f"<h{min(lvl,6)}>{_inline(s[lvl:].strip())}</h{min(lvl,6)}>")
            i += 1
            continue

        if s.startswith(">"):
            out.append(f"<blockquote>{_inline(s[1:].strip())}</blockquote>")
            i += 1
            continue

        if s in ("---", "***"):
            out.append("<hr>")
            i += 1
            continue

        if s.startswith(("- ", "* ")):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_inline(s[2:])}</li>")
            i += 1
            continue

        if in_list:
            out.append("</ul>")
            in_list = False

        if s:
            out.append(f"<p>{_inline(s)}</p>")
        i += 1

    if in_list:
        out.append("</ul>")

    body = "\n".join(out)
    return f"""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>八字命盘解读</title>
<style>
 :root{{
   --ink:#1a2332; --ink-2:#4a5568; --muted:#8896a8;
   --line:#e6ecf3; --card:#ffffff; --bg:#eef3f9;
   --brand:#3d6fb4; --brand-2:#5b8fd6;
   --good:#2f855a; --good-2:#68b48a; --mid:#94a3b8; --warn:#c07a2c; --bad:#b0453f;
 }}
 *{{box-sizing:border-box}}
 body{{
   margin:0; padding:32px 16px 64px;
   font-family:-apple-system,"PingFang SC","Helvetica Neue",sans-serif;
   color:var(--ink); line-height:1.75; background:var(--bg);
   background-image:radial-gradient(1200px 500px at 50% -10%, #dce9f8 0%, transparent 60%);
 }}
 .sheet{{max-width:860px;margin:0 auto;background:var(--card);border-radius:18px;
   box-shadow:0 1px 2px rgba(26,35,50,.04),0 12px 40px -12px rgba(26,35,50,.18);
   padding:40px 44px 48px;border:1px solid rgba(255,255,255,.7)}}
 h1{{font-size:24px;line-height:1.4;margin:0 0 4px;letter-spacing:-.3px}}
 h1+h2,h2:first-of-type{{margin-top:28px}}
 h2{{font-size:18px;margin:36px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);
   color:var(--ink);letter-spacing:-.2px}}
 h3{{font-size:15px;margin:22px 0 8px;color:var(--brand)}}
 p{{margin:10px 0;color:var(--ink-2)}}
 strong{{color:var(--ink);font-weight:600}}
 blockquote{{margin:14px 0;padding:14px 18px;background:#f4f8fd;border-left:3px solid var(--brand-2);
   border-radius:0 10px 10px 0;color:var(--ink-2);font-size:14.5px}}
 blockquote p{{margin:4px 0}}
 table{{border-collapse:separate;border-spacing:0;width:100%;margin:16px 0;font-size:14px;
   border:1px solid var(--line);border-radius:10px;overflow:hidden}}
 th{{background:#f7fafd;font-weight:600;color:var(--ink-2);font-size:13px;letter-spacing:.2px}}
 th,td{{padding:9px 12px;border-bottom:1px solid var(--line);text-align:center}}
 tr:last-child td{{border-bottom:0}}
 tbody tr:nth-child(even){{background:#fbfdff}}
 ul{{padding-left:20px;margin:10px 0}}
 li{{margin:7px 0;color:var(--ink-2)}}
 code{{background:#eef3f9;padding:2px 6px;border-radius:4px;font-size:13px}}
 pre{{background:#f7fafd;border:1px solid var(--line);border-radius:10px;padding:16px 18px;
   overflow-x:auto;font-size:13px;line-height:1.9}}
 pre code{{background:none;padding:0}}
 hr{{border:0;border-top:1px solid var(--line);margin:28px 0}}
 .bar{{letter-spacing:-1px;font-size:15px}}
 .bar5{{color:var(--good)}} .bar4{{color:var(--good-2)}} .bar3{{color:var(--mid)}}
 .bar2{{color:var(--warn)}} .bar1{{color:var(--bad)}}
 @media(max-width:640px){{ .sheet{{padding:24px 18px 32px;border-radius:14px}} h1{{font-size:20px}} th,td{{padding:7px 8px;font-size:13px}} }}
</style></head><body><div class="sheet">{body}</div></body></html>"""
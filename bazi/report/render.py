"""报告生成（面向大众读者）。

原则
----
1. 不出现"课程""老师""出处"等字样，直接给结论。
2. 通俗优先：每条先给一句人话标题，再展开解释。
3. 只有参考级别的提示才加「仅供参考」标记。
4. 保留术语小词典，用生活化语言解释。
"""
from __future__ import annotations

from ..data.knowledge import day_pillar, shensha_note
from ..core.wuxing import bar as wx_bar

PILLARS = [("year", "年柱"), ("month", "月柱"), ("day", "日柱"), ("hour", "时柱")]

GLOSSARY = {
    "四柱": "出生的年、月、日、时各配两个字，一共八个字，所以也叫八字。",
    "天干": "外在的你——别人看得见的样子、说话做事的风格。",
    "地支": "内在的你——真实的想法、脾气底色，以及家庭关系。",
    "日主": "代表你自己，就是出生那一天的那个字。整份报告都围绕它说。",
    "月令": "你出生的月份，判断能量强弱最关键的一个字。",
    "十神": "把其他几个字跟你的关系分成十类。比如正官＝管着你的，正财＝你能拿到的实惠。",
    "藏干": "地支里还藏着的字，相当于「表面之下还有一层」。",
    "纳音": "一种老式的分类名字，现在只作参考。",
    "十二长生": "把能量从生到灭分成十二个阶段，这里是看月份落在哪一段。",
    "旬空": "六十甲子每十个一轮，轮空的两个位置叫「空亡」。",
    "旺衰": "你自身能量是强还是弱。偏弱要补，偏旺要泄。",
    "得令": "出生月份帮不帮你。这一项最要紧。",
    "得地": "地支里有没有跟你同类的字给你撑腰。",
    "得势": "天干上有没有生你的字（印）。",
    "得助": "天干上有没有跟你同类的字（比肩劫财）。",
    "格局": "命局的类型，好比车的型号。入格的人稳当，不入格的人起伏大，但大富大贵常在其中。",
    "用神": "对你最有用的那种能量——可以理解成「该往哪个方向使劲」。",
    "大运": "每十年为一段的运势背景。",
    "流年": "每一年的运势，一年一换。",
    "六亲": "父母、兄弟、配偶、子女这些跟你最近的人。",
    "比肩劫财": "跟你同类的字，代表兄弟姐妹、朋友、同行竞争者。",
    "食神伤官": "你「生」出来的字，代表表达、才华、点子，也代表子女。",
    "正财偏财": "你「克」的字，代表钱、现实利益，男命也代表异性。",
    "正官七杀": "「克」你的字，代表规矩、压力、职位。",
    "正印偏印": "生你的字，代表庇护、学历、长辈（尤其母亲）。",
    "空亡": "就是「旬空」，意思是这一格暂时使不上力。",
    "桃花": "代表吸引力、人缘、异性缘。",
    "驿马": "代表走动、搬迁、出差。",
    "羊刃": "一股刚猛之气，主竞争，也主磕碰受伤。",
    "华盖": "偏孤高，喜欢艺术、玄思，不爱热闹。",
    "魁罡": "四个特定日子，性格刚烈、有主见。",
    "胎元": "受孕那个月，多看先天体质。",
    "命宫": "一个辅助参照位。",
    "身宫": "跟命宫并列的参照位。",
    "真太阳时": "按出生地经度和地球公转修正过的真实太阳时间，八字按这个算。",
}

SEASON = {"寅": "初春", "卯": "仲春", "辰": "暮春", "巳": "初夏", "午": "盛夏", "未": "长夏",
          "申": "初秋", "酉": "仲秋", "戌": "暮秋", "亥": "初冬", "子": "隆冬", "丑": "残冬"}


def _summary(chart: dict, claims: dict) -> str:
    dm = chart["day_master"]
    strong = dm.get("strength") == "强"
    season = SEASON.get(dm.get("month_zhi"), "")
    ys = [c for c in claims.get("claims", []) if c.get("category") == "用神"]
    cand = (ys[0].get("params") or {}).get("candidates") if ys else None
    if cand and any(x in ("印", "比劫") for x in cand):
        advice = "宜多借力——靠学习、长辈和同伴，别一个人硬扛。"
    elif cand:
        advice = "能量偏旺，宜多输出——把劲儿用在做事和表达上。"
    else:
        advice = ""
    return (f"你是「{dm['gan']}{dm['wx']}」命，生于{season}（{dm.get('month_zhi')}月），"
            f"整体偏{'强' if strong else '弱'}。{advice}")


def _pillar_table(c: dict) -> str:
    p = c["pillars"]
    rows = [
        ("天干", [p[k]["gan"] for k, _ in PILLARS]),
        ("地支", [p[k]["zhi"] for k, _ in PILLARS]),
        ("十神", [p[k]["shishen"] for k, _ in PILLARS]),
        ("藏干", ["/".join(p[k]["canggan"]) for k, _ in PILLARS]),
        ("藏干十神", ["/".join(p[k]["canggan_shishen"]) for k, _ in PILLARS]),
        ("纳音", [p[k]["nayin"] for k, _ in PILLARS]),
        ("月令阶段", [p[k]["dishi"] for k, _ in PILLARS]),
        ("旬空", [p[k]["xunkong"] for k, _ in PILLARS]),
    ]
    head = "| | " + " | ".join(cn for _, cn in PILLARS) + " |"
    sep = "|---|" + "---|" * len(PILLARS)
    body = "\n".join("| " + n + " | " + " | ".join(v) + " |" for n, v in rows)
    return "\n".join([head, sep, body])


def _item(h: dict) -> list[str]:
    """一条提示：人话标题 + 展开解释 + （仅 C 级）参考标记。"""
    t = h.get("title") or h.get("name")
    body = h.get("plain") or h.get("claim")
    out = [f"- **{t}**：{body}"]
    if h.get("level") == "C":
        out.append("  - 这类说法仅供参考，不必当真")
    return out


def _fortune_section(f: dict, chart: dict) -> list[str]:
    L: list[str] = []
    L.append("## 六、综合判断\n")
    L.append("**这段在说什么**：把前面零零碎碎的结论拼成一张图——"
             "你这盘强在哪、弱在哪、哪十年最顺、该往哪走。\n")

    L.append("### 1. 大方向\n")
    for t in f.get("trend", []):
        L.append(f"- {t}")
    use = "、".join(f.get("yongshen", {}).get("use", [])) or "—"
    L.append(f"- 你这一盘「宜」的是 **{use}** 这一路，"
             "遇到属这类的人和事会顺一些，碰到相反的就吃力些。")
    L.append("")

    rows = [d for d in f.get("dayun", []) if (d.get("start_age") or 0) <= 70]
    if rows:
        L.append("### 2. 大运一览\n")
        L.append("| 年龄 | 走势 | 大运 | 十神 | 评价 |")
        L.append("|---|---|---|---|---|")
        by = int((chart.get("time", {}).get("solar_date") or "2000")[:4])
        for d in rows:
            a0 = int(round(d["start_age"]))
            y0 = by + a0
            L.append(f"| {a0}–{a0+10} 岁 | {d.get('bar','')} | {d['ganzhi']} "
                     f"| {d['shishen'] or '—'} | {d['label']} |")
        L.append("")
        L.append("> 「顺」＝这段大运的五行正好是你需要的；「滞」＝正相反。"
                 "只是背景色，具体还要看每年怎么走。\n")

    def _one_line(text: str) -> str:
        return (text.split("。")[0] + "。") if "。" in text else text

    L.append("### 3. 你的优势\n")
    if f.get("pros"):
        for h in f["pros"]:
            L.append(f"- **{h['title']}**：{_one_line(h['plain'])}")
    else:
        L.append("- 这一盘没有特别突出的助力项，属于靠自己一点点积累的类型——"
                 "不是坏事，很多做成事的人都是这种盘。")
    L.append("")
    if f.get("cons"):
        L.append("### 4. 要多留意的\n")
        for h in f["cons"]:
            L.append(f"- **{h['title']}**：{_one_line(h['plain'])}")
        L.append("")

    if f.get("recent"):
        L.append("### 5. 近几年的起落\n")
        L.append("| 年份 | 流年 | 性质 |")
        L.append("|---|---|---|")
        for r in f["recent"]:
            L.append(f"| {r['year']} | {r['ganzhi']} | {r['label']} |")
        L.append("")
        g, b = f.get("upcoming_good_years") or [], f.get("upcoming_bad_years") or []
        if g:
            L.append(f"- 相对顺的年份：**{'、'.join(map(str, g))}**")
        if b:
            L.append(f"- 相对吃力的年份：**{'、'.join(map(str, b))}**，这几年少做大决定、别加杠杆。")
        L.append("")

    if f.get("advice"):
        L.append("### 6. 给你的建议\n")
        for i, a in enumerate(f["advice"], 1):
            L.append(f"{i}. {a}")
        L.append("")
    return L


def render(chart: dict, claims: dict, suiyun: list[dict] | None = None,
           title: str = "八字命盘解读", fortune: dict | None = None) -> str:
    p = chart["pillars"]
    dm = chart["day_master"]
    t = chart["time"]
    inp = chart["input"]
    L: list[str] = []

    L.append(f"# {title}\n")
    L.append(f"> **一句话：**{_summary(chart, claims)}\n")

    cal = inp.get("calendar", "solar")
    L.append("## 你的出生时间\n")
    if cal == "lunar" and inp.get("lunar_input"):
        L.append(f"- 输入：**农历 {inp['lunar_input']['text']} {inp['birth'][11:16]}**"
                 f"　{'男' if inp['gender'] == 'M' else '女'}　{inp['place'].get('name', '')}")
    else:
        L.append(f"- 输入：**{inp['birth'][:16]}**（阳历）"
                 f"　{'男' if inp['gender'] == 'M' else '女'}　{inp['place'].get('name', '')}")
    L.append(f"- 原始公历钟表时间：{inp['birth'][:16]}")
    L.append(f"- 标准时间：{t['civil']}" + ("（已回拨夏令时 1 小时）" if t['dst_applied'] else ""))
    if t['used'] == 'true_solar':
        L.append(f"- 排盘采用真太阳时：{t['true_solar']}（较标准时间 {t['offset_min']:+.1f} 分钟）")
    else:
        L.append("- 排盘采用标准时间，未启用真太阳时校正。")
    L.append(f"- 排盘日期：{t['solar_date']}（农历 {t['lunar_date']}）")
    if t["boundary_warning"]:
        L.append("- ⚠️ **离节气交界不到 2 小时**，若记错十几分钟，月柱会变，建议核对出生证明。")
    if t["used"] == "true_solar" and abs(t["offset_min"]) >= 60:
        L.append(f"- ⚠️ **时差较大**：出生地比北京时间差 {abs(t['offset_min']):.0f} 分钟，"
                 "时辰因此受影响，请确认出生地填对。")
    L.append("")

    # 命盘
    L.append("## 一、你的八字盘（四柱）\n")
    L.append("**这段在说什么**：把出生时间换成八个字。年柱＝祖上与童年，月柱＝父母与青年，"
             "日柱＝你自己与婚姻，时柱＝子女与晚年。\n")
    L.append(_pillar_table(chart))
    L.append("")
    L.append("**这张表每一行是什么意思**\n")
    L.append("- **天干**：外在的你——别人看得见的样子、说话做事的风格")
    L.append("- **地支**：内在的你——真实的想法、脾气底色、家庭底子")
    L.append("- **十神**：这一柱跟你的关系。比如正官＝管束你的，正财＝能拿到的实惠，"
             "印＝庇护你的，食伤＝你表达出来的")
    L.append("- **藏干**：地支里还藏着的字，相当于「表面上还有一层」")
    L.append("- **藏干十神**：藏着的那些字跟你的关系，比天干更隐、更内在")
    L.append("- **纳音**：一种老式分类（如「路旁土」），现在只作参考")
    L.append("- **月令阶段**：你的能量正处在「生—旺—衰—绝」十二个阶段里的哪一段")
    L.append("- **旬空**：这一柱轮空的两个字，代表该方面容易落空或延后")
    L.append("")
    L.append("**四柱各管哪一段人生**\n")
    L.append("- **年柱**：祖上、童年（大约 0–16 岁）")
    L.append("- **月柱**：父母、青年（16–32 岁），也是看你能量强弱最关键的")
    L.append("- **日柱**：你自己和婚姻（32–48 岁）；日干＝你本人，日支＝配偶宫")
    L.append("- **时柱**：子女、晚年（48 岁以后），也看晚景与住所")
    L.append("")
    L.append(f"- **日主**（你自己）：{dm['gan']}{dm['wx']}（{dm['yin_yang']}）")
    L.append(f"- **月令**（最关键的字）：{dm['month_zhi']}")
    ex = chart.get("extra", {})
    L.append(f"- 胎元 {ex.get('taiyuan')}　命宫 {ex.get('minggong')}　身宫 {ex.get('shengong')}")
    L.append("")

    # 日柱速查
    gz = (chart.get("facts") or {}).get("day_gz") or (p["day"]["gan"] + p["day"]["zhi"])
    dp = day_pillar(gz)
    if dp:
        L.append(f"### 你的日柱：{gz}（民间分等：{dp['level']}）\n")
        L.append(dp["brief"])
        L.append("")
        L.append("> 日柱分「上中下等」是民间的简便说法，只当参考——"
                 "一柱定不了全局，还要看另外三柱怎么配。\n")

    # 神煞
    OVERRIDE = {
        "空亡": "这一格暂时使不上力，代表某方面容易落空或延后，不代表凶。",
        "桃花": "代表吸引力、人缘、异性缘，也代表审美和表达。",
        "寡宿": "偏独立、不爱依赖人，感情上晚熟或宁缺毋滥。",
        "孤辰": "性格偏独，喜欢一个人待着，不太爱凑热闹。",
        "将星": "有统御力，适合带团队、管事情。",
        "华盖": "偏孤高，喜欢艺术、玄思，不太合群。",
        "羊刃": "一股刚猛之气，主竞争心强，也要防磕碰。",
        "驿马": "走动多，容易离家、出差、搬迁。",
        "魁罡": "性子刚、有主见，不太服管。",
        "文昌": "读书、写作、考试这类事比较有优势。",
        "天乙贵人": "关键时刻容易遇到帮你的长辈或贵人。",
        "太极贵人": "爱琢磨、好学，对道理类的东西感兴趣。",
        "禄神": "代表稳定的收入和福气，也代表人脉。",
        "金舆": "与配偶或家庭的助力有关。",
        "红鸾": "感情机会多，容易有喜事。",
        "天喜": "心情容易轻快，也主喜事。",
    }
    seen_ss: set[str] = set()
    ss = []
    for x in (chart.get("shensha") or []):
        if x["name"] in seen_ss:
            continue
        note = OVERRIDE.get(x["name"]) or shensha_note(x["name"])
        if not note:
            continue
        seen_ss.add(x["name"])
        ss.append((x["name"], note))
    if ss:
        L.append("### 你带的几个神煞\n")
        for name, note in ss[:6]:
            L.append(f"- **{name}**：{note}")
        L.append("")
        L.append("> 神煞名目上百个，真正用得上的不多，看看就好，别被名字吓到。\n")

    # 旺衰
    d = dm.get("strength_detail") or {}
    cond = d.get("conditions") or {}
    lv, coarse = dm.get("strength_level"), dm.get("strength")
    L.append("## 二、你的能量强弱（旺衰）\n")
    L.append("**这段在说什么**：判断你自身能量偏强还是偏弱。偏强要「泄」，偏弱要「补」，"
             "后面所有建议都从这里来。\n")
    L.append(f"### 结论：**{lv}**" + ("" if lv == coarse else f"（粗分：{coarse}）") + "\n")
    L.append("| 判断条件 | 是否满足 | 通俗解释 |")
    L.append("|---|---|---|")
    L.append(f"| 得令 | {'✓' if cond.get('de_ling') else '✗'} | 出生月份帮不帮你 |")
    L.append(f"| 得地 | {'✓' if cond.get('de_di') else '✗'} | 地支里有没有你的根 |")
    L.append(f"| 得势 | {'✓' if cond.get('de_yin') else '✗'} | 天干上有没有生你的字 |")
    L.append(f"| 得助 | {'✓' if cond.get('de_bi') else '✗'} | 天干上有没有同类帮你 |")
    L.append("")
    for r in d.get("reasons", []):
        L.append(f"- {r}")
    L.append("")

    # 五行结构
    wx = (chart.get("facts") or {}).get("wuxing") or {}
    if wx:
        L.append("## 三、你的五行结构\n")
        L.append("**这段在说什么**：看八个字里木火土金水各占多少。"
                 "哪一路太重、哪一路太轻，性格和处境就往那边偏。\n")
        bars = wx_bar(wx["pct"])
        L.append("```")
        for k in "木火土金水":
            L.append(f"{k}  {bars[k]}  {wx['pct'][k]:5.1f}%")
        L.append("```")
        L.append("")
        for n in wx.get("notes", []):
            L.append(f"- {n}")
        L.append("")

    # 格局
    g = chart.get("geju") or {}
    L.append("## 四、你的命局类型（格局）\n")
    L.append("**这段在说什么**：命局好比车的型号。入格的人稳当、起伏小；不入格的人起伏大，"
             "但大富大贵反而常在其中——**不入格不代表命差**。\n")
    L.append(f"**{g.get('ge')}**（{g.get('purity')}）\n")
    if g.get("specials"):
        for s in g["specials"]:
            L.append(f"- 特殊结构：**{s['name']}** —— {s['reason']}")
    else:
        L.append("- 没走到特殊结构（很常见，不用在意）")
    L.append("")

    # 用神
    by_cat: dict[str, list[dict]] = {}
    for h in claims.get("claims", []):
        by_cat.setdefault(h.get("category") or "其他", []).append(h)

    L.append("## 五、你该往哪使劲（用神）\n")
    L.append("**这段在说什么**：这一节告诉你最该补、最该借的那股劲儿是什么。\n")
    if by_cat.get("用神"):
        for h in by_cat["用神"]:
            L.extend(_item(h))
    else:
        L.append("- 这一盘需要人工判断，程序给不出结论。")
    L.append("")

    if fortune:
        L.extend(_fortune_section(fortune, chart))

    # 具体提示
    L.append("## 七、具体看一看\n")
    order = ["六亲", "婚姻", "事业", "性情", "其他"]
    cats = [c for c in order if c in by_cat] + [c for c in by_cat if c not in order and c != "用神"]
    for cat in cats:
        items = by_cat.get(cat) or []
        if not items:
            continue
        L.append(f"### {cat}\n")
        for h in items:
            L.extend(_item(h))
        L.append("")

    # 流年
    if suiyun:
        L.append("## 八、未来几年\n")
        L.append("**这段在说什么**：每年天干地支都在变，会跟你原局产生冲、合这些关系，"
                 "只是「可能发生什么」的提示，不是断言。\n")
        L.append("| 年份 | 流年 | 关系 | 提示 |")
        L.append("|---|---|---|---|")
        for y in suiyun:
            ev = "、".join(f"{e['pillar_cn']}支{e['type']}" for e in y["events"]) or "—"
            note = "；".join([y.get("base_note") or ""] + list(y["notes"])).strip("；")
            L.append(f"| {y['year']} | {y['ganzhi']} | {ev} | {note} |")
        L.append("")

    # 词典
    text = "\n".join(L)
    used = [(k, v) for k, v in GLOSSARY.items() if k in text]
    if used:
        L.append("## 九、里面这些词是什么意思\n")
        for k, v in used:
            L.append(f"- **{k}**：{v}")
        L.append("")

    return "\n".join(L)

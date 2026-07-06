#!/usr/bin/env python3
"""Render software-engineering diagrams for schools/conferences as SVG files.

This intentionally uses only Python's standard library so it can run in a
minimal environment without Mermaid CLI, Node, Graphviz, or image packages.
"""
from __future__ import annotations

import html
import os
import textwrap
from pathlib import Path
from typing import Iterable


OUT_DIR = Path(os.environ.get("DESKTOP", "/home/wyt1115/Desktop")) / "xju-feiyue-diagrams"

FONT = (
    '"Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC", '
    '"WenQuanYi Zen Hei", Arial, sans-serif'
)
SERIF = '"Noto Serif CJK SC", "Songti SC", serif'

INK = "#172033"
MUTED = "#637083"
LINE = "#8FA1B7"
BLUE = "#E8F2FF"
BLUE_D = "#2E6FD8"
GREEN = "#EAF8F0"
GREEN_D = "#24935A"
YELLOW = "#FFF6DB"
YELLOW_D = "#C48316"
RED = "#FDEEEE"
RED_D = "#D34A4A"
PURPLE = "#F1ECFF"
PURPLE_D = "#7657C8"
GRAY = "#F6F8FB"
GRAY_D = "#7B8794"
WHITE = "#FFFFFF"


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def wrap_lines(text: str, width: int = 14) -> list[str]:
    out: list[str] = []
    for raw in str(text).split("\n"):
        if not raw:
            out.append("")
            continue
        # Chinese characters are roughly square, latin words need wrapping too.
        if len(raw) <= width:
            out.append(raw)
        else:
            out.extend(textwrap.wrap(raw, width=width, break_long_words=True))
    return out


class SVG:
    def __init__(self, width: int, height: int, title: str) -> None:
        self.width = width
        self.height = height
        self.title = title
        self.parts: list[str] = []

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(
        self,
        x: float,
        y: float,
        text: str,
        *,
        size: int = 16,
        color: str = INK,
        anchor: str = "middle",
        weight: str = "400",
        family: str = FONT,
        width: int | None = None,
        line_height: int | None = None,
    ) -> None:
        lines = wrap_lines(text, width) if width else str(text).split("\n")
        lh = line_height or int(size * 1.32)
        start = y - (len(lines) - 1) * lh / 2
        for i, line in enumerate(lines):
            self.add(
                f'<text x="{x:.1f}" y="{start + i * lh:.1f}" '
                f'font-family="{esc(family)}" font-size="{size}" font-weight="{weight}" '
                f'fill="{color}" text-anchor="{anchor}" dominant-baseline="middle">{esc(line)}</text>'
            )

    def title_block(self, subtitle: str | None = None) -> None:
        self.text(44, 42, self.title, size=26, weight="700", anchor="start", family=SERIF)
        if subtitle:
            self.text(44, 76, subtitle, size=14, color=MUTED, anchor="start")

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str = "",
        *,
        fill: str = WHITE,
        stroke: str = LINE,
        rx: int = 12,
        sw: float = 1.4,
        size: int = 15,
        color: str = INK,
        weight: str = "500",
        wrap: int | None = None,
        dash: bool = False,
    ) -> None:
        dash_attr = ' stroke-dasharray="7 5"' if dash else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>'
        )
        if text:
            self.text(x + w / 2, y + h / 2, text, size=size, color=color, weight=weight, width=wrap)

    def ellipse(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        text: str = "",
        *,
        fill: str = WHITE,
        stroke: str = LINE,
        sw: float = 1.4,
        size: int = 15,
        color: str = INK,
        weight: str = "500",
        wrap: int | None = None,
    ) -> None:
        self.add(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
        if text:
            self.text(cx, cy, text, size=size, color=color, weight=weight, width=wrap)

    def diamond(
        self,
        cx: float,
        cy: float,
        w: float,
        h: float,
        text: str,
        *,
        fill: str = YELLOW,
        stroke: str = YELLOW_D,
        size: int = 14,
        wrap: int = 12,
    ) -> None:
        pts = f"{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}"
        self.add(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        self.text(cx, cy, text, size=size, width=wrap, weight="600")

    def actor(self, x: float, y: float, label: str) -> None:
        self.add(f'<circle cx="{x}" cy="{y}" r="15" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>')
        self.add(f'<line x1="{x}" y1="{y+15}" x2="{x}" y2="{y+58}" stroke="{INK}" stroke-width="1.8"/>')
        self.add(f'<line x1="{x-28}" y1="{y+34}" x2="{x+28}" y2="{y+34}" stroke="{INK}" stroke-width="1.8"/>')
        self.add(f'<line x1="{x}" y1="{y+58}" x2="{x-24}" y2="{y+92}" stroke="{INK}" stroke-width="1.8"/>')
        self.add(f'<line x1="{x}" y1="{y+58}" x2="{x+24}" y2="{y+92}" stroke="{INK}" stroke-width="1.8"/>')
        self.text(x, y + 122, label, size=15, weight="600", width=10)

    def database(self, x: float, y: float, w: float, h: float, text: str, *, fill: str = GRAY) -> None:
        eh = 22
        self.add(f'<path d="M{x},{y+eh/2} C{x},{y-eh/2} {x+w},{y-eh/2} {x+w},{y+eh/2} '
                 f'L{x+w},{y+h-eh/2} C{x+w},{y+h+eh/2} {x},{y+h+eh/2} {x},{y+h-eh/2} Z" '
                 f'fill="{fill}" stroke="{LINE}" stroke-width="1.5"/>')
        self.add(f'<ellipse cx="{x+w/2}" cy="{y+eh/2}" rx="{w/2}" ry="{eh/2}" '
                 f'fill="{fill}" stroke="{LINE}" stroke-width="1.5"/>')
        self.add(f'<ellipse cx="{x+w/2}" cy="{y+h-eh/2}" rx="{w/2}" ry="{eh/2}" '
                 f'fill="none" stroke="{LINE}" stroke-width="1.2"/>')
        self.text(x + w / 2, y + h / 2 + 4, text, size=14, weight="600", width=16)

    def arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        label: str | None = None,
        *,
        color: str = LINE,
        dash: bool = False,
        width: float = 1.6,
    ) -> None:
        dash_attr = ' stroke-dasharray="7 5"' if dash else ""
        self.add(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-width="{width}" marker-end="url(#arrow)"{dash_attr}/>'
        )
        if label:
            self.rect((x1 + x2) / 2 - 58, (y1 + y2) / 2 - 13, 116, 26, label,
                      fill="#FFFFFFEE", stroke="#D9E1EA", rx=7, size=12, color=MUTED, wrap=15)

    def path_arrow(
        self,
        pts: Iterable[tuple[float, float]],
        label: str | None = None,
        *,
        color: str = LINE,
        dash: bool = False,
    ) -> None:
        pairs = list(pts)
        d = "M " + " L ".join(f"{x},{y}" for x, y in pairs)
        dash_attr = ' stroke-dasharray="7 5"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.6" '
                 f'marker-end="url(#arrow)"{dash_attr}/>')
        if label and len(pairs) >= 2:
            x1, y1 = pairs[len(pairs) // 2 - 1]
            x2, y2 = pairs[len(pairs) // 2]
            self.rect((x1 + x2) / 2 - 56, (y1 + y2) / 2 - 13, 112, 26, label,
                      fill="#FFFFFFEE", stroke="#D9E1EA", rx=7, size=12, color=MUTED, wrap=14)

    def note(self, x: float, y: float, w: float, h: float, text: str) -> None:
        self.rect(x, y, w, h, text, fill="#FFFDF3", stroke="#E5D28E", rx=8, size=13, color="#6B5A1E", wrap=18)

    def render(self) -> str:
        return "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}">',
            "<defs>",
            '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/>',
            "</marker>",
            '<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">',
            '<feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#1B2A41" flood-opacity="0.10"/>',
            "</filter>",
            "</defs>",
            f'<rect x="0" y="0" width="{self.width}" height="{self.height}" fill="#FBFCFE"/>',
            *self.parts,
            "</svg>",
        ])

    def save(self, name: str) -> None:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        (OUT_DIR / name).write_text(self.render(), encoding="utf-8")


def use_case() -> None:
    c = SVG(1320, 860, "第4章 模块用例图：导师/院校库 + CCF 会议截稿")
    c.title_block("参与者包含匿名访客、外部系统与管理员；共 7 个核心用例。")
    c.actor(110, 230, "匿名访客")
    c.actor(110, 610, "管理员")
    c.actor(1210, 410, "外部系统\n爬虫/seed")
    c.rect(275, 120, 760, 630, "系统边界：/schools 与 /conferences", fill="#FFFFFF", stroke="#C9D6E4", rx=18, size=18, weight="700")
    uses = [
        (430, 220, "检索导师"),
        (655, 220, "按学校/学院/职称/\n招生/风评筛选"),
        (880, 220, "查看导师\n详情抽屉"),
        (430, 455, "浏览 CCF\n会议清单"),
        (655, 455, "查看会议\n截稿时间轴"),
        (880, 455, "自动更新\n会议截稿"),
        (655, 645, "手动触发\n重爬/重载数据"),
    ]
    for x, y, text in uses:
        c.ellipse(x, y, 98, 48, text, fill=BLUE, stroke=BLUE_D, wrap=12, weight="600")
    c.arrow(165, 270, 338, 222)
    c.arrow(165, 270, 557, 222)
    c.arrow(165, 270, 782, 222)
    c.arrow(165, 270, 338, 455)
    c.arrow(165, 270, 557, 455)
    c.arrow(1165, 455, 978, 455)
    c.arrow(165, 650, 555, 645)
    c.arrow(518, 220, 557, 220, "include", dash=True)
    c.arrow(782, 220, 528, 220, "include", dash=True)
    c.arrow(528, 455, 557, 455, "extend", dash=True)
    c.arrow(742, 645, 852, 488, "include", dash=True)
    c.save("01-use-case.svg")


def dfd() -> None:
    c = SVG(1720, 1080, "第4章 功能级 DFD：爬取 → 抽取 → 入库 → 只读查询")
    c.title_block("重排版：生产流、存储流、查询流分层展示，减少交叉并明确每条数据流标签。")

    # External entities.
    c.rect(70, 220, 210, 78, "外部系统\nccfddl / DDG /\nDeepSeek / claw", fill=YELLOW, stroke=YELLOW_D, wrap=16)
    c.rect(70, 420, 210, 66, "管理员", fill=PURPLE, stroke=PURPLE_D)
    c.rect(1470, 190, 165, 66, "匿名访客", fill=GREEN, stroke=GREEN_D)

    # Processes: top production pipeline, right-side query/display pipeline.
    c.ellipse(405, 305, 86, 56, "P1\n采集与爬取", fill=BLUE, stroke=BLUE_D, wrap=12)
    c.ellipse(660, 305, 92, 56, "P2\n信息抽取与\n标准化", fill=BLUE, stroke=BLUE_D, wrap=12)
    c.ellipse(920, 305, 96, 56, "P3\n快照入库与\nmanifest 生成", fill=BLUE, stroke=BLUE_D, wrap=12)
    c.ellipse(1280, 645, 95, 58, "P4\n只读查询服务", fill=BLUE, stroke=BLUE_D, wrap=12)
    c.ellipse(1280, 220, 95, 58, "P5\n前端展示与\n交互", fill=BLUE, stroke=BLUE_D, wrap=12)

    # Data stores in a separate storage layer.
    c.database(410, 655, 215, 104, "D1\nschools.sqlite\n导师/院校只读库")
    c.database(715, 655, 240, 104, "D2\nconferences.sqlite\n会议截稿只读库")
    c.database(1025, 655, 210, 104, "D3\nmanifest.json\n版本/哈希/计数")

    # Clear lane captions.
    c.text(70, 150, "外部输入", anchor="start", size=15, color=MUTED, weight="700")
    c.text(350, 150, "数据生产管线", anchor="start", size=15, color=MUTED, weight="700")
    c.text(430, 590, "只读快照存储层", anchor="start", size=15, color=MUTED, weight="700")
    c.text(1190, 150, "查询与展示", anchor="start", size=15, color=MUTED, weight="700")

    # Production flow.
    c.arrow(280, 260, 325, 292, "网页/YAML/搜索结果")
    c.arrow(280, 450, 333, 332, "手动重爬/重载")
    c.arrow(491, 305, 568, 305, "原始页面与候选结果")
    c.arrow(752, 305, 824, 305, "结构化导师/会议数据")

    # Snapshot writes. Routed downward and then into each store to avoid overlap.
    c.path_arrow([(890, 360), (890, 525), (520, 525), (520, 655)], "advisor / school / dept")
    c.path_arrow([(920, 360), (920, 585), (835, 585), (835, 655)], "conference / deadline")
    c.path_arrow([(950, 360), (950, 525), (1130, 525), (1130, 655)], "schema / sha256 / counts")

    # Query flow: visitor talks to frontend, frontend talks vertically to P4.
    c.arrow(1470, 220, 1375, 220, "检索/浏览操作")
    c.arrow(1280, 278, 1280, 587, "HTTP GET\n/schools /conferences")
    c.path_arrow([(1190, 645), (1110, 645), (1110, 759)], "读取元数据")
    c.path_arrow([(1185, 645), (835, 645), (835, 759)], "会议只读 SQL")
    c.path_arrow([(1185, 665), (520, 665), (520, 759)], "导师只读 SQL")
    c.arrow(1280, 587, 1280, 278, "JSON 响应", dash=True)
    c.arrow(1375, 220, 1470, 220, "页面结果", dash=True)

    c.note(
        395,
        865,
        820,
        92,
        "边界说明：D1/D2/D3 由 supervisor-claw、seed 管线和会议爬虫产出；业务模块只读挂载 SQLite 快照，不通过 ORM 写入这些外部库。",
    )
    c.save("02-functional-dfd.svg")


def er_model() -> None:
    c = SVG(1820, 1360, "第5章 外部数据模型 E-R：schools.sqlite / conferences.sqlite")
    c.title_block("独立只读库，不由业务 ORM 管理；导师库来自 supervisor-claw，会议库来自 seed/爬虫管线。")

    def entity(x: int, y: int, w: int, name: str, attrs: list[str], color: str) -> tuple[int, int, int, int]:
        row_h = 25
        h = 44 + row_h * len(attrs)
        c.rect(x, y, w, h, "", fill=WHITE, stroke="#B7C5D6", rx=8)
        c.rect(x, y, w, 44, name, fill=color, stroke="#B7C5D6", rx=8, size=17, weight="700")
        for i, a in enumerate(attrs):
            c.text(x + 14, y + 58 + i * row_h, a, size=13, anchor="start", color=INK)
        return x, y, w, h

    school = entity(90, 150, 250, "SCHOOL", ["code PK", "name_cn", "name_en"], BLUE)
    dept = entity(420, 150, 280, "DEPARTMENT", ["school_code FK", "code PK", "name_cn"], BLUE)
    advisor = entity(90, 410, 360, "ADVISOR", [
        "id PK", "school_code FK", "name_cn / name_en", "title", "homepage / source_url",
        "email / email_obfuscated", "research_interests JSON", "is_recruiting",
        "reputation_tag", "enriched_summary", "last_enriched_at",
    ], GREEN)
    appt = entity(520, 445, 285, "APPOINTMENT", ["id PK", "advisor_id FK", "school_code FK", "dept_code FK"], GREEN)
    quota = entity(90, 860, 300, "QUOTA", ["id PK", "advisor_id FK", "year", "degree", "count", "confidence", "raw_text", "source_url"], YELLOW)
    evaln = entity(460, 860, 330, "EVALUATION", ["id PK", "advisor_id FK", "source", "source_url", "content", "rating", "posted_at"], YELLOW)
    trace = entity(860, 860, 300, "TRACE", ["id PK", "advisor_id FK", "step_idx", "kind", "label", "detail"], YELLOW)
    conf = entity(1080, 170, 420, "CONFERENCE", [
        "id PK", "abbr / name_full", "field / tier / publisher", "dblp / homepage",
        "cycle / location / conf_date", "deadline", "crawl_state", "confidence / source_url",
        "last_checked_at / next_check_at", "target_year", "submissions / accepted / acceptance_rate",
    ], PURPLE)
    log = entity(1230, 860, 320, "CRAWL_LOG", ["id PK", "conference_id FK", "checked_at", "source", "status", "message"], RED)

    def mid(box: tuple[int, int, int, int], side: str) -> tuple[float, float]:
        x, y, w, h = box
        if side == "r":
            return x + w, y + h / 2
        if side == "l":
            return x, y + h / 2
        if side == "b":
            return x + w / 2, y + h
        return x + w / 2, y

    c.arrow(*mid(school, "r"), *mid(dept, "l"), "1:N")
    c.arrow(*mid(school, "b"), 205, 410, "1:N")
    c.arrow(*mid(advisor, "r"), *mid(appt, "l"), "1:N")
    c.arrow(*mid(dept, "b"), 662, 445, "1:N")
    c.arrow(230, 702, 230, 860, "1:N")
    c.arrow(310, 702, 625, 860, "1:N")
    c.arrow(390, 702, 1010, 860, "1:N")
    c.arrow(*mid(conf, "b"), 1390, 860, "1:N")
    c.note(1220, 1180, 430, 100, "说明：CRAWL_LOG 可作为审计扩展表；若实现未落库，可由日志系统承担同等职责。")
    c.note(90, 1180, 820, 100, "只读挂载：API 使用 mode=ro + immutable=1 打开 SQLite；业务服务负责查询、筛选、组装 JSON，不负责外部库迁移。")
    c.save("03-external-data-er.svg")


def class_diagram() -> None:
    c = SVG(1600, 1060, "第6章 数据模型/类图：前端页面、路由、查询服务与只读库")
    c.title_block("展示 /schools 与 /conferences 的主要类/模块依赖。")

    def klass(x: int, y: int, w: int, name: str, members: list[str], color: str) -> None:
        h = 54 + 28 * len(members)
        c.rect(x, y, w, h, "", fill=WHITE, stroke="#B7C5D6", rx=8)
        c.rect(x, y, w, 44, name, fill=color, stroke="#B7C5D6", rx=8, size=16, weight="700")
        for i, m in enumerate(members):
            c.text(x + 16, y + 62 + i * 28, m, anchor="start", size=13, color=INK)

    klass(70, 145, 280, "SchoolsPage", ["selectedSchool", "filters / sort", "pickedId", "queryMeta()", "queryList()", "queryDetail()"], BLUE)
    klass(70, 520, 280, "ConferencesPage", ["field / filters", "view", "queryConferences()", "classifyDeadline()"], BLUE)
    klass(430, 130, 300, "SchoolsRoute", ["getSchoolsMeta()", "listAdvisors()", "getAdvisorDetail(id)"], GREEN)
    klass(430, 520, 300, "ConferencesRoute", ["listConferences()", "reloadConferences()", "crawlConferences()"], GREEN)
    klass(815, 115, 330, "SchoolsQueryService", ["query_schools_meta()", "query_advisor_rows()", "query_advisor_detail()", "build_where()", "escape_fts()", "order_by()"], YELLOW)
    klass(815, 500, 330, "ConferencesQueryService", ["list_conferences()"], YELLOW)
    klass(815, 720, 330, "ConferencesCrawler", ["crawl_sync()", "fetch_ccfddl()", "search_ddg()", "ask_deepseek()", "derive_state()", "next_check()"], RED)
    klass(1230, 155, 290, "SchoolsEngineHolder", ["sqlite_path", "manifest", "get_engine()", "force_reload()", "dispose()"], PURPLE)
    klass(1230, 500, 290, "ConferencesEngineHolder", ["sqlite_path", "manifest", "get_engine()", "force_reload()", "dispose()"], PURPLE)
    c.database(1240, 820, 260, 105, "ReadOnlySQLite\nschools.sqlite\nconferences.sqlite")
    c.arrow(350, 260, 430, 220)
    c.arrow(350, 615, 430, 615)
    c.arrow(730, 220, 815, 220)
    c.arrow(730, 610, 815, 565)
    c.arrow(730, 655, 815, 780)
    c.arrow(1145, 220, 1230, 250)
    c.arrow(1145, 565, 1230, 590)
    c.arrow(1375, 365, 1375, 820)
    c.arrow(1375, 700, 1375, 820)
    c.arrow(980, 325, 1240, 850)
    c.arrow(980, 588, 1240, 870)
    c.arrow(980, 910, 1240, 900)
    c.save("04-data-model-class.svg")


def sequence_advisor_search() -> None:
    c = SVG(1580, 1040, "第6章 顺序图：导师融合搜索（拼音 + FTS5 + LIKE 三路 OR）")
    c.title_block("同一关键词可通过中文、完整拼音或首字母命中导师。")
    xs = [100, 340, 590, 850, 1100, 1360]
    labels = ["匿名访客", "SchoolsPage", "/schools/list", "SchoolsQueryService", "PinyinIndex", "schools.sqlite"]
    for x, lab in zip(xs, labels):
        c.rect(x - 70, 125, 140, 46, lab, fill=BLUE if x < 500 else GREEN if x < 800 else YELLOW, stroke=LINE, size=13, wrap=12)
        c.add(f'<line x1="{x}" y1="171" x2="{x}" y2="920" stroke="#CFD8E3" stroke-width="1.2" stroke-dasharray="6 6"/>')
    steps = [
        (100, 340, 220, "输入 q 与筛选条件"),
        (340, 590, 285, "GET /schools/list"),
        (590, 850, 350, "query_advisor_rows()"),
        (850, 850, 415, "转义 FTS5 特殊字符"),
        (850, 1100, 480, "若含拉丁字母: match(q)"),
        (1100, 850, 545, "advisor_id 集合"),
        (850, 1360, 620, "FTS5 MATCH OR LIKE OR id IN(...)"),
        (1360, 850, 685, "advisor 基础行 + total"),
        (850, 1360, 750, "批量查询 department"),
        (1360, 850, 815, "学院列表"),
        (850, 590, 870, "合并导师行"),
        (590, 340, 925, "PaginatedAdvisors JSON"),
        (340, 100, 970, "展示导师表格"),
    ]
    for x1, x2, y, label in steps:
        if x1 == x2:
            c.path_arrow([(x1, y), (x1 + 80, y), (x1 + 80, y + 36), (x1, y + 36)], label)
        else:
            c.arrow(x1, y, x2, y, label)
    c.note(980, 390, 380, 80, "纯中文输入跳过拼音索引；仍通过 FTS5 与 LIKE 命中 CJK 子串。")
    c.save("05-sequence-advisor-fusion-search.svg")


def sequence_conference_update() -> None:
    c = SVG(1740, 1120, "第6章 顺序图：会议自动更新三级降级")
    c.title_block("降级顺序：ccfddl YAML → DDG 搜索页面 → DeepSeek 结构化抽取。")
    xs = [90, 330, 560, 790, 1020, 1260, 1480, 1640]
    labels = ["定时任务/\n管理员", "ConferencesCrawler", "ccfddl YAML", "DDG Search", "DeepSeek", "conferences.sqlite", "manifest.json", "EngineHolder"]
    for x, lab in zip(xs, labels):
        c.rect(x - 72, 125, 144, 52, lab, fill=BLUE, stroke=LINE, size=13, wrap=12)
        c.add(f'<line x1="{x}" y1="177" x2="{x}" y2="1000" stroke="#CFD8E3" stroke-width="1.2" stroke-dasharray="6 6"/>')
    y = 230
    c.arrow(90, y, 330, y, "crawl_sync()")
    y += 62
    c.arrow(330, y, 1260, y, "读取 due rows")
    y += 62
    c.arrow(1260, y, 330, y, "待检查会议")
    y += 62
    c.arrow(330, y, 560, y, "allconf/allacc")
    y += 62
    c.arrow(560, y, 330, y, "YAML 或失败")
    c.rect(265, 535, 1400, 325, "loop 每个待检查会议", fill="#FFFFFF88", stroke="#D7E0EA", rx=14, size=14, color=MUTED)
    c.note(290, 575, 250, 70, "优先：ccfddl 匹配成功，直接抽取 deadline、地点、会期、录取率。")
    c.arrow(330, 610, 560, 610, "匹配 abbr/alias")
    c.arrow(560, 670, 330, 670, "结构化字段")
    c.note(650, 575, 290, 70, "降级 1：ccfddl 未命中，使用 DDG 搜索 CFP/deadline 页面。")
    c.arrow(330, 735, 790, 735, "搜索候选页面")
    c.arrow(790, 795, 330, 795, "摘要与 URL")
    c.note(980, 575, 310, 70, "降级 2：页面文本不足或需要结构化判断时调用 DeepSeek。")
    c.arrow(330, 735, 1020, 735, "页面文本/有限上下文", dash=True)
    c.arrow(1020, 795, 330, 795, "JSON found/deadline/confidence", dash=True)
    c.arrow(330, 900, 1260, 900, "原子更新动态字段")
    c.arrow(330, 950, 1480, 950, "写 sha256/counts")
    c.arrow(330, 1000, 1640, 1000, "force_reload()")
    c.save("06-sequence-conference-update-fallback.svg")


def sequence_advisor_detail() -> None:
    c = SVG(1580, 1040, "第6章 顺序图：导师详情多表联合加载")
    c.title_block("详情抽屉一次请求聚合 advisor、department、quota、evaluation、trace 与用户扩展信息。")
    xs = [95, 330, 560, 800, 1040, 1280, 1480]
    labels = ["匿名访客", "AdvisorTable/\nDrawer", "/schools/{id}", "SchoolsQueryService", "schools.sqlite", "UGC Overlay", "主业务库"]
    for x, lab in zip(xs, labels):
        c.rect(x - 70, 125, 140, 52, lab, fill=BLUE if x < 500 else GREEN if x < 700 else YELLOW, stroke=LINE, size=13, wrap=12)
        c.add(f'<line x1="{x}" y1="177" x2="{x}" y2="920" stroke="#CFD8E3" stroke-width="1.2" stroke-dasharray="6 6"/>')
    steps = [
        (95, 330, 230, "点击导师姓名/详情"),
        (330, 560, 290, "GET /schools/{id}"),
        (560, 800, 350, "query_advisor_detail(id)"),
        (800, 1040, 410, "advisor + school"),
        (1040, 800, 470, "基础信息"),
        (800, 1040, 530, "appointment + department"),
        (1040, 800, 590, "学院任职"),
        (800, 1040, 650, "quota / evaluation / trace"),
        (1040, 800, 710, "嵌套记录"),
        (800, 560, 770, "AdvisorDetail"),
        (560, 1280, 830, "overlay_ugc_detail()"),
        (1280, 1480, 875, "note_count/is_starred"),
        (1480, 1280, 920, "用户扩展信息"),
        (1280, 560, 965, "合并详情"),
    ]
    for x1, x2, y, label in steps:
        c.arrow(x1, y, x2, y, label)
    c.arrow(560, 1005, 330, 1005, "AdvisorDetail JSON")
    c.arrow(330, 1028, 95, 1028, "展示详情抽屉")
    c.save("07-sequence-advisor-detail-load.svg")


def state_crawl() -> None:
    c = SVG(1200, 720, "第6章 状态图：会议 crawl_state")
    c.title_block("已截止为终态，不再进入自动抓取队列。")
    c.ellipse(110, 350, 28, 28, "", fill=INK, stroke=INK)
    c.rect(240, 275, 190, 105, "未公布\nunannounced", fill=YELLOW, stroke=YELLOW_D, weight="700")
    c.rect(570, 275, 190, 105, "已公布\nannounced", fill=GREEN, stroke=GREEN_D, weight="700")
    c.rect(900, 275, 190, 105, "已截止\nclosed", fill=RED, stroke=RED_D, weight="700")
    c.ellipse(1140, 350, 30, 30, "", fill=WHITE, stroke=INK, sw=2)
    c.ellipse(1140, 350, 20, 20, "", fill=INK, stroke=INK)
    c.arrow(138, 350, 240, 350, "新年度初始化 / deadline=null")
    c.arrow(430, 350, 570, 350, "抽取到未来 deadline")
    c.arrow(760, 350, 900, 350, "deadline < today")
    c.arrow(1090, 350, 1110, 350, "终态")
    c.path_arrow([(335, 275), (335, 190), (245, 190), (245, 275)], "未找到 CFP\n+1d")
    c.path_arrow([(665, 275), (665, 190), (575, 190), (575, 275)], "复核/延期\n+5d")
    c.path_arrow([(335, 380), (335, 520), (995, 520), (995, 380)], "抽取到过期 deadline")
    c.note(440, 575, 340, 60, "next_check_at：未公布 +1 天，已公布 +5 天，已截止 null。")
    c.save("08-state-conference-crawl-state.svg")


def activity_advisor() -> None:
    c = SVG(1280, 1180, "第6章 活动图：导师融合匹配")
    c.title_block("FTS5、LIKE 与拼音索引三路 OR 合并，再叠加筛选和排序。")
    c.ellipse(640, 120, 38, 24, "开始", fill=INK, stroke=INK, color=WHITE, size=13)
    c.rect(535, 180, 210, 58, "接收 q 与筛选条件", fill=BLUE, stroke=BLUE_D)
    c.diamond(640, 310, 190, 90, "q 是否为空")
    c.rect(120, 390, 245, 70, "只应用学校/学院/职称/\n招生/风评筛选", fill=GREEN, stroke=GREEN_D, wrap=13)
    c.rect(535, 390, 210, 58, "转义 FTS5 特殊字符", fill=BLUE, stroke=BLUE_D)
    c.rect(410, 510, 190, 58, "构造 FTS5 MATCH", fill=YELLOW, stroke=YELLOW_D)
    c.rect(640, 510, 190, 58, "构造 LIKE 子串", fill=YELLOW, stroke=YELLOW_D)
    c.diamond(870, 535, 210, 90, "q 是否含拉丁字母")
    c.rect(790, 665, 190, 58, "查询拼音/首字母索引", fill=PURPLE, stroke=PURPLE_D)
    c.rect(1010, 665, 170, 58, "跳过拼音索引", fill=GRAY, stroke=GRAY_D)
    c.rect(610, 800, 230, 62, "三路结果 OR 合并", fill=GREEN, stroke=GREEN_D)
    c.rect(535, 920, 250, 62, "拼接 WHERE 与 ORDER BY", fill=BLUE, stroke=BLUE_D)
    c.rect(535, 1010, 250, 62, "查询 advisor 分页与 total", fill=BLUE, stroke=BLUE_D)
    c.rect(535, 1100, 250, 62, "批量加载 departments\n并返回导师列表", fill=BLUE, stroke=BLUE_D)
    c.arrow(640, 144, 640, 180)
    c.arrow(640, 238, 640, 265)
    c.arrow(545, 310, 365, 425, "是")
    c.arrow(640, 355, 640, 390, "否")
    c.arrow(365, 425, 535, 950)
    c.arrow(640, 448, 500, 510)
    c.arrow(640, 448, 735, 510)
    c.arrow(745, 448, 835, 495)
    c.arrow(870, 580, 885, 665, "是")
    c.arrow(975, 535, 1050, 665, "否")
    c.arrow(505, 568, 640, 800)
    c.arrow(735, 568, 700, 800)
    c.arrow(885, 723, 790, 800)
    c.arrow(1050, 723, 830, 800)
    c.arrow(725, 862, 660, 920)
    c.arrow(660, 982, 660, 1010)
    c.arrow(660, 1072, 660, 1100)
    c.ellipse(660, 1175, 36, 22, "结束", fill=INK, stroke=INK, color=WHITE, size=13)
    c.arrow(660, 1162, 660, 1166)
    c.save("09-activity-advisor-fusion-match.svg")


def activity_conference() -> None:
    c = SVG(1400, 1320, "第6章 活动图：会议三级降级抓取")
    c.title_block("按 due rows 批量处理；每条会议依次尝试 ccfddl、DDG、DeepSeek。")
    c.ellipse(700, 110, 38, 24, "开始", fill=INK, stroke=INK, color=WHITE, size=13)
    c.rect(590, 165, 220, 58, "读取 due conferences", fill=BLUE, stroke=BLUE_D)
    c.diamond(700, 295, 210, 90, "是否有待抓取记录")
    c.rect(970, 260, 190, 58, "结束：updated=0", fill=GRAY, stroke=GRAY_D)
    c.rect(590, 390, 220, 58, "拉取 ccfddl allconf/allacc", fill=BLUE, stroke=BLUE_D)
    c.rect(590, 500, 220, 58, "遍历会议", fill=BLUE, stroke=BLUE_D)
    c.diamond(700, 635, 210, 90, "ccfddl 是否匹配")
    c.rect(250, 735, 260, 72, "从 YAML 抽取 deadline/\n地点/会期/录取率", fill=GREEN, stroke=GREEN_D, wrap=14)
    c.rect(650, 735, 230, 58, "DDG 搜索 CFP 页面", fill=YELLOW, stroke=YELLOW_D)
    c.diamond(765, 875, 210, 90, "是否得到有效页面文本")
    c.rect(540, 985, 220, 58, "DeepSeek 基于页面文本抽取 JSON", fill=PURPLE, stroke=PURPLE_D, wrap=15)
    c.rect(820, 985, 230, 58, "DeepSeek 基于有限上下文判断", fill=PURPLE, stroke=PURPLE_D, wrap=15)
    c.diamond(700, 1110, 210, 90, "抽取是否成功")
    c.rect(250, 1130, 220, 58, "校验日期与置信度", fill=GREEN, stroke=GREEN_D)
    c.rect(920, 1130, 260, 58, "仅更新检查时间与下次排期", fill=RED, stroke=RED_D, wrap=16)
    c.rect(250, 1220, 220, 58, "推导 crawl_state\n并写入临时 SQLite", fill=GREEN, stroke=GREEN_D, wrap=16)
    c.rect(590, 1220, 230, 58, "原子替换 SQLite\n生成 manifest", fill=BLUE, stroke=BLUE_D, wrap=15)
    c.rect(930, 1220, 210, 58, "只读引擎热加载", fill=BLUE, stroke=BLUE_D)
    c.arrow(700, 134, 700, 165)
    c.arrow(700, 223, 700, 250)
    c.arrow(805, 295, 970, 290, "否")
    c.arrow(700, 340, 700, 390, "是")
    c.arrow(700, 448, 700, 500)
    c.arrow(700, 558, 700, 590)
    c.arrow(595, 635, 510, 765, "是")
    c.arrow(700, 680, 765, 735, "否")
    c.arrow(765, 793, 765, 830)
    c.arrow(710, 875, 650, 985, "是")
    c.arrow(820, 875, 935, 985, "否")
    c.arrow(650, 1043, 675, 1065)
    c.arrow(935, 1043, 725, 1065)
    c.arrow(595, 1110, 470, 1160, "是")
    c.arrow(805, 1110, 920, 1160, "否")
    c.arrow(380, 1188, 380, 1220)
    c.arrow(470, 1249, 590, 1249)
    c.arrow(1180, 1160, 1170, 1249)
    c.arrow(820, 1249, 930, 1249)
    c.ellipse(1245, 1249, 34, 22, "结束", fill=INK, stroke=INK, color=WHITE, size=13)
    c.arrow(1140, 1249, 1210, 1249)
    c.path_arrow([(470, 1278), (470, 1300), (700, 1300), (700, 558)], "还有会议", dash=True)
    c.save("10-activity-conference-fallback-crawl.svg")


def test_focus() -> None:
    c = SVG(1320, 760, "第7章 测试设计重点")
    c.title_block("围绕搜索命中、状态终态与降级兜底验证模块可靠性。")
    tests = [
        (100, 170, "拼音全拼搜索\njiangshaofeng", GREEN),
        (100, 310, "首字母搜索\njsf", GREEN),
        (100, 450, "CJK 子串搜索\n学习", GREEN),
        (515, 170, "closed 终态\n不再抓取", RED),
        (515, 310, "ccfddl 失败后\n降级 DDG", YELLOW),
        (515, 450, "DDG 无有效页面后\n降级 DeepSeek", PURPLE),
        (515, 590, "抽取失败后\n保留旧值并排下次检查", GRAY),
    ]
    results = [
        (960, 230, "命中同一导师", GREEN),
        (960, 450, "命中研究方向含\n机器学习的导师", GREEN),
        (960, 170, "next_check_at=null", RED),
        (960, 330, "仍可得到候选\nCFP 文本", YELLOW),
        (960, 545, "返回 found=false\n或低置信 JSON", PURPLE),
        (960, 650, "更新 last_checked_at", GRAY),
    ]
    for x, y, t, col in tests:
        c.rect(x, y, 260, 70, t, fill=col, stroke=LINE, wrap=15)
    for x, y, t, col in results:
        c.rect(x, y, 260, 70, t, fill=col, stroke=LINE, wrap=15)
    c.arrow(360, 205, 960, 265)
    c.arrow(360, 345, 960, 265)
    c.arrow(360, 485, 960, 485)
    c.arrow(775, 205, 960, 205)
    c.arrow(775, 345, 960, 365)
    c.arrow(775, 485, 960, 580)
    c.arrow(775, 625, 960, 685)
    c.note(95, 675, 690, 54, "断言：拼音全拼、首字母、中文子串三种写法都要覆盖；会议抓取必须验证终态和降级路径。")
    c.save("11-test-focus.svg")


def main() -> None:
    use_case()
    dfd()
    er_model()
    class_diagram()
    sequence_advisor_search()
    sequence_conference_update()
    sequence_advisor_detail()
    state_crawl()
    activity_advisor()
    activity_conference()
    test_focus()
    print(f"Rendered SVG diagrams to: {OUT_DIR}")
    for p in sorted(OUT_DIR.glob("*.svg")):
        print(p.name)


if __name__ == "__main__":
    main()

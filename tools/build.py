#!/usr/bin/env python3
"""Generate Light + Dark Architectural Ma animated SVG plates and README.md.

    python3 tools/build.py
    python3 tools/build.py --check
"""
import argparse
import base64
from collections.abc import Callable
from dataclasses import dataclass, fields
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = Path(__file__).resolve().parent / "icons"
_USED_ICONS: set[str] = set()
_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


@dataclass(frozen=True, slots=True)
class Palette:
    plaster: str
    paper: str
    stone: str
    border: str
    rule: str
    ink: str
    slab: str
    slab_stroke: str
    slab_text: str
    slab_mid: str
    body: str
    muted: str
    line_mid: str
    line_soft: str
    iris: str
    iris_bright: str
    iris_soft: str
    iris_ink: str

    def __post_init__(self) -> None:
        for f in fields(self):
            val = getattr(self, f.name)
            if f.name == "slab_stroke" and val == "none":
                continue
            if not _HEX_COLOR_RE.fullmatch(val):
                allowed = "#rgb/#rrggbb hex or 'none'" if f.name == "slab_stroke" else "#rgb/#rrggbb hex"
                raise ValueError(
                    f"Invalid color for Palette.{f.name}: {val!r} — use {allowed} in tools/build.py."
                )


_PALETTE_FIELDS = frozenset(f.name for f in fields(Palette))


class _TrackedPalette(Palette):
    __slots__ = ("_accessed",)

    def __init__(self, palette: Palette, accessed: set[str]) -> None:
        object.__setattr__(self, "_accessed", accessed)
        for name in _PALETTE_FIELDS:
            object.__setattr__(self, name, getattr(palette, name))

    def __getattribute__(self, name: str) -> object:
        val = object.__getattribute__(self, name)
        if name in _PALETTE_FIELDS:
            object.__getattribute__(self, "_accessed").add(name)
        return val


THEMES: dict[str, Palette] = {
    "light": Palette(
        plaster="#f3f1eb",
        paper="#faf9f5",
        stone="#eae6dc",
        border="#dcd6c8",
        rule="#c4bdb0",
        ink="#191b20",
        slab="#191b20",
        slab_stroke="none",
        slab_text="#f3f1eb",
        slab_mid="#6f7582",
        body="#4a463f",
        muted="#676258",
        line_mid="#b4ada0",
        line_soft="#cfc8ba",
        iris="#3b69c8",
        iris_bright="#82a9f7",
        iris_soft="#e3eaf8",
        iris_ink="#244899",
    ),
    "dark": Palette(
        plaster="#141820",
        paper="#1b202b",
        stone="#1f2533",
        border="#2a3242",
        rule="#384256",
        ink="#eeece6",
        slab="#0b0e14",
        slab_stroke="#333e52",
        slab_text="#eeece6",
        slab_mid="#7b869c",
        body="#b7b4ac",
        muted="#8a877f",
        line_mid="#525d73",
        line_soft="#394356",
        iris="#6d99f2",
        iris_bright="#98b9fa",
        iris_soft="#1b2944",
        iris_ink="#8db4f8",
    ),
}

STATS = {
    "pi-mini-mode": "9.7K+ downloads",
    "pi-final-model": "1.8K+ downloads",
    "goose-2fa": "200+ users",
    "goose-notes-utools": "4K+ users",
    "goose-mark": "1.7K+ users",
    "goose-monitor": "1.9K+ users",
}

FONTS = """
  .serif{font-family:"Iowan Old Style","Palatino Linotype",Georgia,"Songti SC","STSong","Noto Serif SC",serif}
  .sans{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display",system-ui,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC","JetBrains Mono",sans-serif}
  .mono{font-family:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;font-variant-numeric:tabular-nums}
"""


def icon_b64(name: str) -> str:
    _USED_ICONS.add(name)
    data = (ICONS / f"{name}.png").read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def arrow_ne(cx: float, cy: float, color: str, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx} {cy}) scale({scale})" '
        f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M-5 5 L5 -5 M-2 -5 H5 V2"/></g>'
    )


def embedded_icon(name: str, x: float, y: float, size: float, rx: float, uid: str, border: str) -> str:
    b64 = icon_b64(name)
    clip_id = f"ic{uid}"
    return (
        f'<defs><clipPath id="{clip_id}">'
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}"/>'
        f'</clipPath></defs>'
        f'<image href="{b64}" x="{x}" y="{y}" width="{size}" height="{size}" '
        f'clip-path="url(#{clip_id})" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}" '
        f'fill="none" stroke="{border}" stroke-width="1"/>'
    )


def frame(w: int, h: int, uid: str, label: str, P: Palette, css: str, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" preserveAspectRatio="xMidYMid meet">
  <defs>
    <clipPath id="fr{uid}"><rect x="0" y="0" width="{w}" height="{h}" rx="18"/></clipPath>
  </defs>
  <style>
{FONTS}{css}
  @media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
  </style>
  <g clip-path="url(#fr{uid})">
    <rect width="{w}" height="{h}" fill="{P.plaster}"/>
{body}
  </g>
  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="17.25" fill="none" stroke="{P.border}" stroke-width="1.5"/>
</svg>
"""


def slab_stroke_attr(P: Palette) -> str:
    return "" if P.slab_stroke == "none" else f' stroke="{P.slab_stroke}" stroke-width="1.2"'


def block(P: Palette, tag: str) -> str:
    css = """
  .bk-drag{animation:bk-drag 7s cubic-bezier(.22,1,.36,1) infinite}
  .bk-rule{transform-origin:92px 218px;animation:bk-rule 7s cubic-bezier(.22,1,.36,1) infinite}
  .bk-caret{animation:bk-caret 1.2s steps(1,end) infinite}
  @keyframes bk-drag{0%,16%,100%{transform:translateY(0)}44%,72%{transform:translateY(48px)}}
  @keyframes bk-rule{0%,28%,82%,100%{transform:scaleX(0);opacity:0}44%,70%{transform:scaleX(1);opacity:1}}
  @keyframes bk-caret{0%,49%{opacity:1}50%,100%{opacity:0}}
"""
    ss = slab_stroke_attr(P)
    body = f"""    <!-- Left Animated Architectural Editor Plate -->
    <rect x="40" y="34" width="600" height="272" rx="10" fill="{P.paper}" stroke="{P.border}" stroke-width="1.5"/>
    <rect x="86" y="72" width="154" height="14" rx="3" fill="{P.ink}"/>
    <rect x="86" y="102" width="388" height="7" rx="3.5" fill="{P.line_mid}"/>
    <rect x="86" y="120" width="310" height="7" rx="3.5" fill="{P.line_soft}"/>

    <g class="bk-drag">
      <rect x="74" y="140" width="468" height="58" rx="8" fill="{P.slab}"{ss}/>
      <g fill="{P.iris}">
        <circle cx="94" cy="161" r="2.3"/><circle cx="102" cy="161" r="2.3"/>
        <circle cx="94" cy="169" r="2.3"/><circle cx="102" cy="169" r="2.3"/>
        <circle cx="94" cy="177" r="2.3"/><circle cx="102" cy="177" r="2.3"/>
      </g>
      <rect x="122" y="158" width="218" height="7.5" rx="3.8" fill="{P.slab_text}" opacity=".94"/>
      <rect class="bk-caret" x="348" y="153" width="2.5" height="17" rx="1" fill="{P.iris_bright}"/>
      <rect x="122" y="175" width="144" height="5.5" rx="2.8" fill="{P.slab_mid}"/>
    </g>

    <rect class="bk-rule" x="92" y="218" width="460" height="3" rx="1.5" fill="{P.iris}"/>
    <rect x="86" y="256" width="292" height="7" rx="3.5" fill="{P.line_soft}"/>

    <line x1="672" y1="42" x2="672" y2="298" stroke="{P.border}" stroke-width="1.2"/>

    {embedded_icon("block", 708, 48, 52, 12, f"Blk{tag}", P.border)}
    <text class="serif" x="778" y="88" font-size="44" font-weight="700" letter-spacing="-0.8" fill="{P.ink}">Block</text>
    {arrow_ne(1148, 72, P.muted, 1.15)}

    <text class="sans" x="708" y="148" font-size="22" font-weight="600" fill="{P.ink}">本地 Markdown 块笔记，打开文件夹就能写</text>
    <text class="sans" x="708" y="186" font-size="18" fill="{P.body}">免登录直读本地 .md，支持十万字长文与思维导图。</text>
    <text class="sans" x="708" y="218" font-size="18" fill="{P.body}">自带插件商店与 AI 对比改稿，支持全局速记和出图。</text>

    <line x1="708" y1="252" x2="1156" y2="252" stroke="{P.border}" stroke-width="1.2"/>
    <text class="mono" x="708" y="286" font-size="16" font-weight="500" fill="{P.iris_ink}">block.cooool.top</text>
    <text class="mono" x="1156" y="286" text-anchor="end" font-size="15.5" fill="{P.muted}">macOS · Windows · Linux</text>"""
    return frame(1200, 340, f"B{tag}", "Block，本地 Markdown 块笔记", P, css, body)


def pi_mini_mode(P: Palette, tag: str) -> str:
    css = """
  .pm-n1{animation:pm-fold 7.5s cubic-bezier(.22,1,.36,1) infinite}
  .pm-n2{animation:pm-fold 7.5s cubic-bezier(.22,1,.36,1) .14s infinite}
  .pm-n3{animation:pm-fold 7.5s cubic-bezier(.22,1,.36,1) .28s infinite}
  .pm-bar{transform-origin:756px 118px;animation:pm-bar 7.5s cubic-bezier(.22,1,.36,1) infinite}
  @keyframes pm-fold{0%,16%,100%{opacity:.72;transform:translateY(0)}44%,76%{opacity:.12;transform:translateY(26px)}}
  @keyframes pm-bar{0%,22%,100%{transform:scaleX(.86)}46%,76%{transform:scaleX(1)}}
"""
    ss = slab_stroke_attr(P)
    stat = STATS["pi-mini-mode"]
    body = f"""    <text class="serif" x="46" y="56" font-size="31" font-weight="700" letter-spacing="-0.4" fill="{P.ink}">pi-mini-mode</text>
    <rect x="516" y="31" width="166" height="30" rx="15" fill="{P.iris_soft}"/>
    <text class="mono" x="599" y="51" text-anchor="middle" font-size="13.5" font-weight="500" fill="{P.iris_ink}">{stat}</text>

    <text class="sans" x="46" y="96" font-size="18" fill="{P.body}">把思考和工具调用折成过程树，支持看子代理、预览图片与换主题。</text>

    <rect x="46" y="116" width="366" height="34" rx="8" fill="{P.stone}"/>
    <text class="mono" x="62" y="138" font-size="14.5" fill="{P.ink}">pi install npm:@each1024/pi-mini-mode</text>

    <line x1="712" y1="28" x2="712" y2="148" stroke="{P.border}" stroke-width="1.2"/>
    {arrow_ne(1152, 38, P.muted, 1.0)}

    <rect class="pm-n1" x="756" y="50" width="320" height="6" rx="3" fill="{P.line_mid}"/>
    <rect class="pm-n2" x="756" y="66" width="256" height="6" rx="3" fill="{P.line_mid}" opacity=".8"/>
    <rect class="pm-n3" x="756" y="82" width="290" height="6" rx="3" fill="{P.line_soft}"/>

    <g class="pm-bar">
      <rect x="756" y="106" width="368" height="28" rx="6" fill="{P.slab}"{ss}/>
      <circle cx="776" cy="120" r="4.5" fill="{P.iris}"/>
      <rect x="792" y="117" width="114" height="6" rx="3" fill="{P.slab_text}" opacity=".92"/>
      <rect x="1044" y="117" width="62" height="6" rx="3" fill="{P.iris_bright}"/>
    </g>"""
    return frame(1200, 176, f"PM{tag}", "pi-mini-mode，Pi 紧凑模式扩展", P, css, body)


def pi_final_model(P: Palette, tag: str) -> str:
    css = """
  .pf-glide{animation:pf-glide 7.5s cubic-bezier(.22,1,.36,1) infinite}
  .pf-spark{transform-origin:1138px 96px;animation:pf-spark 7.5s cubic-bezier(.22,1,.36,1) infinite}
  @keyframes pf-glide{0%,16%{transform:translateX(0);opacity:0}26%{opacity:1}68%{transform:translateX(142px);opacity:1}80%,100%{transform:translateX(142px);opacity:0}}
  @keyframes pf-spark{0%,56%,100%{transform:scale(.76);opacity:.42}70%,84%{transform:scale(1.22);opacity:1}}
"""
    ss = slab_stroke_attr(P)
    stat = STATS["pi-final-model"]
    body = f"""    <text class="serif" x="46" y="56" font-size="31" font-weight="700" letter-spacing="-0.4" fill="{P.ink}">pi-final-model</text>
    <rect x="516" y="31" width="166" height="30" rx="15" fill="{P.iris_soft}"/>
    <text class="mono" x="599" y="51" text-anchor="middle" font-size="13.5" font-weight="500" fill="{P.iris_ink}">{stat}</text>

    <text class="sans" x="46" y="96" font-size="18" fill="{P.body}">工作模型跑完工具后，交给你指定的模型写出最终答复。</text>

    <rect x="46" y="116" width="382" height="34" rx="8" fill="{P.stone}"/>
    <text class="mono" x="62" y="138" font-size="14.5" fill="{P.ink}">pi install npm:@each1024/pi-final-model</text>

    <line x1="712" y1="28" x2="712" y2="148" stroke="{P.border}" stroke-width="1.2"/>
    {arrow_ne(1152, 38, P.muted, 1.0)}

    <rect x="756" y="76" width="92" height="40" rx="7" fill="{P.paper}" stroke="{P.border}" stroke-width="1.5"/>
    <text class="mono" x="802" y="101" text-anchor="middle" font-size="13.5" fill="{P.muted}">WORK</text>

    <line x1="856" y1="96" x2="1004" y2="96" stroke="{P.rule}" stroke-width="1.8"/>
    <circle class="pf-glide" cx="858" cy="96" r="6.5" fill="{P.iris}"/>

    <rect x="1012" y="76" width="102" height="40" rx="7" fill="{P.slab}"{ss}/>
    <text class="mono" x="1063" y="101" text-anchor="middle" font-size="13.5" font-weight="500" fill="{P.slab_text}">FINAL</text>
    <path class="pf-spark" d="M1138 88.6l2.4 5 5 2.4-5 2.4-2.4 5-2.4-5-5-2.4 5-2.4Z" fill="{P.iris}"/>"""
    return frame(1200, 176, f"PF{tag}", "pi-final-model，Pi 双模型总结扩展", P, css, body)


def goose_row(uid: str, icon: str, name: str, desc: str, stat: str, delay: float, P: Palette, tag: str) -> str:
    css = f"""
  .gs-dot{{transform-origin:1126px 53px;animation:gs-dot 8s ease-in-out {delay:.1f}s infinite}}
  @keyframes gs-dot{{0%,100%{{opacity:.28;transform:scale(.85)}}20%,35%{{opacity:1;transform:scale(1.18)}}55%{{opacity:.28;transform:scale(.85)}}}}
"""
    body = f"""    {embedded_icon(icon, 36, 31, 44, 10, f"{uid}{tag}", P.border)}
    <text class="mono" x="98" y="60" font-size="20.5" font-weight="600" fill="{P.ink}">{name}</text>
    <line x1="358" y1="30" x2="358" y2="76" stroke="{P.border}" stroke-width="1.2"/>
    <text class="sans" x="382" y="60" font-size="18.5" fill="{P.body}">{desc}</text>
    <text class="mono" x="1102" y="59" text-anchor="end" font-size="15.5" fill="{P.muted}">{stat}</text>
    <circle class="gs-dot" cx="1126" cy="53" r="3.8" fill="{P.iris}"/>
    {arrow_ne(1156, 53, P.muted, 0.95)}"""
    return frame(1200, 106, f"{uid}{tag}", f"{name}，{desc}", P, css, body)


@dataclass(frozen=True)
class Card:
    slug: str
    alt: str
    href: str
    render: Callable[[Palette, str], str]


CARD_GROUPS: tuple[tuple[Card, ...], ...] = (
    (
        Card("block", "Block", "https://github.com/eachann1024/block", block),
    ),
    (
        Card("pi-mini-mode", "pi-mini-mode", "https://github.com/eachann1024/pi-mini-mode", pi_mini_mode),
        Card("pi-final-model", "pi-final-model", "https://github.com/eachann1024/pi-final-model", pi_final_model),
    ),
    (
        Card(
            "goose-2fa",
            "goose-2fa",
            "https://github.com/eachann1024/goose-2fa",
            lambda P, tag: goose_row(
                "G1", "goose-2fa", "goose-2fa",
                "本地 TOTP 验证码，按回车直接粘贴，MCP 绝不返回密钥。",
                STATS["goose-2fa"], 0.0, P, tag,
            ),
        ),
        Card(
            "goose-notes-utools",
            "goose-notes-utools",
            "https://github.com/eachann1024/goose-notes-utools",
            lambda P, tag: goose_row(
                "G2", "goose-notes-utools", "goose-notes-utools",
                "uTools 块笔记，直读本地 .md 目录并支持独立速记小窗。",
                STATS["goose-notes-utools"], 2.0, P, tag,
            ),
        ),
        Card(
            "goose-mark",
            "goose-mark",
            "https://github.com/eachann1024/goose-mark",
            lambda P, tag: goose_row(
                "G3", "goose-mark", "goose-mark",
                "粘贴网址由 AI 归组，支持模板书签直搜与快捷键打开。",
                STATS["goose-mark"], 4.0, P, tag,
            ),
        ),
        Card(
            "goose-monitor",
            "goose-monitor",
            "https://github.com/eachann1024/goose-monitor",
            lambda P, tag: goose_row(
                "G4", "goose-monitor", "goose-monitor",
                "归并子进程与端口占用，按回车整组退出，同时防 PID 复用。",
                STATS["goose-monitor"], 6.0, P, tag,
            ),
        ),
    ),
)


def render_readme(groups: tuple[tuple[Card, ...], ...] = CARD_GROUPS) -> str:
    blocks = []
    for group in groups:
        lines = [
            f'<a href="{card.href}"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="assets/dark/{card.slug}.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="assets/light/{card.slug}.svg">'
            f'<img alt="{card.alt}" src="assets/light/{card.slug}.svg">'
            f"</picture></a>"
            for card in group
        ]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def validate_svg(rel_path: str, content: str) -> list[str]:
    errors: list[str] = []
    try:
        ET.fromstring(content)
    except ET.ParseError as exc:
        errors.append(
            f"Malformed SVG XML in {rel_path}: {exc} — fix the template markup in tools/build.py."
        )
        return errors

    ids = re.findall(r'\bid="([^"]+)"', content)
    seen: set[str] = set()
    dups: list[str] = []
    for elem_id in ids:
        if elem_id in seen and elem_id not in dups:
            dups.append(elem_id)
        seen.add(elem_id)
    if dups:
        errors.append(
            f"Duplicate SVG id(s) in {rel_path}: {', '.join(dups)} — assign unique id prefixes in tools/build.py."
        )

    missing_refs = sorted(set(re.findall(r"url\(#([^)]+)\)", content)) - seen)
    if missing_refs:
        errors.append(
            f"Dangling SVG id reference(s) in {rel_path}: {', '.join(missing_refs)} — define matching ids in tools/build.py."
        )
    return errors


def render_all() -> tuple[dict[str, str], str, set[str], list[str]]:
    _USED_ICONS.clear()
    svgs: dict[str, str] = {}
    errors: list[str] = []
    cards = [card for group in CARD_GROUPS for card in group]

    seen_slugs: set[str] = set()
    for card in cards:
        if card.slug in seen_slugs:
            errors.append(f"Duplicate card slug '{card.slug}' in CARD_GROUPS — use unique slugs in tools/build.py.")
        seen_slugs.add(card.slug)

    accessed_tokens: set[str] = set()
    for theme_name, palette in THEMES.items():
        tag = "L" if theme_name == "light" else "D"
        tracked = _TrackedPalette(palette, accessed_tokens)
        for card in cards:
            rel = f"assets/{theme_name}/{card.slug}.svg"
            content = card.render(tracked, tag)
            svgs[rel] = content
            errors.extend(validate_svg(rel, content))

    unused_tokens = sorted({f.name for f in fields(Palette)} - accessed_tokens)
    if unused_tokens:
        errors.append(
            f"Unused Palette token(s): {', '.join(unused_tokens)} — remove them from Palette and THEMES in tools/build.py."
        )

    unused_stats = sorted(set(STATS) - seen_slugs)
    if unused_stats:
        errors.append(
            f"Unused STATS entry/entries: {', '.join(unused_stats)} — remove them from STATS or add matching cards in tools/build.py."
        )

    return svgs, render_readme(), set(_USED_ICONS), errors


def check_repo(root: Path = ROOT) -> list[str]:
    svgs, readme, used_icons, errors = render_all()

    for rel, content in svgs.items():
        path = root / rel
        if not path.exists():
            errors.append(f"Missing generated SVG: {rel} — run 'python3 tools/build.py' to generate.")
        elif path.read_bytes() != content.encode("utf-8"):
            errors.append(f"Drifted generated SVG: {rel} — run 'python3 tools/build.py' to regenerate.")

    assets_dir = root / "assets"
    if assets_dir.exists():
        for path in sorted(assets_dir.rglob("*.svg")):
            rel = path.relative_to(root).as_posix()
            if rel not in svgs:
                errors.append(
                    f"Orphaned SVG under assets/: {rel} — run 'python3 tools/build.py' to prune stale outputs."
                )

    referenced_paths = set(re.findall(r'(?:src|srcset)="([^"]+)"', readme))
    for path in sorted(root.glob("*.svg")):
        if path.name not in referenced_paths:
            errors.append(
                f"Orphaned root SVG not referenced by README.md: {path.name} — delete the unused file or wire it into tools/build.py."
            )

    readme_path = root / "README.md"
    if not readme_path.exists():
        errors.append("Missing README.md — run 'python3 tools/build.py' to generate.")
    elif readme_path.read_bytes() != readme.encode("utf-8"):
        errors.append("README.md is out of sync with tools/build.py — run 'python3 tools/build.py' to regenerate.")

    icons_dir = root / "tools" / "icons"
    if icons_dir.exists():
        for path in sorted(icons_dir.glob("*.png")):
            if path.stem not in used_icons:
                rel = path.relative_to(root).as_posix()
                errors.append(
                    f"Unused icon: {rel} — delete the orphaned icon or reference it in tools/build.py."
                )

    return errors


def build(root: Path = ROOT) -> int:
    svgs, readme, _used_icons, errors = render_all()
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    for rel, content in svgs.items():
        out = root / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        print(f"{rel:38s} {out.stat().st_size / 1024:5.1f} KB")

    assets_dir = root / "assets"
    if assets_dir.exists():
        for path in sorted(assets_dir.rglob("*.svg")):
            rel = path.relative_to(root).as_posix()
            if rel not in svgs:
                path.unlink()
                print(f"removed {rel}")

    readme_path = root / "README.md"
    readme_path.write_text(readme, encoding="utf-8")
    print(f"{'README.md':38s} {readme_path.stat().st_size / 1024:5.1f} KB")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or verify profile SVG plates and README.md.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated SVGs, README.md, XML validity, and icons without modifying files.",
    )
    args = parser.parse_args(argv)

    if args.check:
        errors = check_repo()
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print(f"OK: {len(THEMES) * sum(len(g) for g in CARD_GROUPS)} SVGs and README.md are in sync with tools/build.py.")
        return 0

    return build()


if __name__ == "__main__":
    raise SystemExit(main())

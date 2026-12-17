"""Chemistry formula rendering (subscripts) and CJK-friendly text wrapping helpers."""

import pygame

from chemical_continent.core.assets import AssetManager


def _tokenize_formula(text: str) -> list[tuple[str, bool]]:
    """将化学式拆分位 (文本段, 是否为下标) 的序列。

    仅将紧跟在英文字母或右括号 ')' 后的数字解析为下标，
    保留前置化学计量数（如 '2NaOH' 中的 '2' 不作为下标）。
    """
    tokens: list[tuple[str, bool]] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        is_sub_trigger = i > 0 and (
            ("A" <= text[i - 1] <= "Z")
            or ("a" <= text[i - 1] <= "z")
            or text[i - 1] == ")"
        )
        if ch.isdigit() and is_sub_trigger:
            j = i
            while j < n and text[j].isdigit():
                j += 1
            tokens.append((text[i:j], True))
            i = j
        else:
            j = i + 1
            while j < n:
                nxt = text[j]
                nxt_trigger = ("A" <= text[j - 1] <= "Z") or ("a" <= text[j - 1] <= "z") or text[j - 1] == ")"
                if nxt.isdigit() and nxt_trigger:
                    break
                j += 1
            tokens.append((text[i:j], False))
            i = j
    return tokens


def render_formula(
    assets: AssetManager,
    text: str,
    size: int,
    color: tuple[int, int, int],
    bold: bool = False,
) -> pygame.Surface:
    """将带有下标数字的化学式（如 Fe2O3、Ca(OH)2、NH3·H2O）渲染为透明表面。"""
    main_font = assets.get_font(size, bold=bold)
    sub_font = assets.get_font(max(10, int(size * 0.68)), bold=bold)
    tokens = _tokenize_formula(text)

    if not tokens:
        return main_font.render("", True, color)

    rendered: list[tuple[pygame.Surface, bool]] = []
    total_w = 0
    main_h = main_font.get_height()
    sub_drop = max(2, int(size * 0.28))

    for segment, is_sub in tokens:
        font = sub_font if is_sub else main_font
        surf = font.render(segment, True, color)
        rendered.append((surf, is_sub))
        total_w += surf.get_width()

    total_h = main_h + (sub_drop if any(sub for _, sub in rendered) else 0)
    out = pygame.Surface((max(1, total_w), max(1, total_h)), pygame.SRCALPHA)

    x = 0
    for surf, is_sub in rendered:
        y = (main_h - surf.get_height() + sub_drop) if is_sub else 0
        out.blit(surf, (x, y))
        x += surf.get_width()
    return out


_NO_LINE_START = frozenset("。，、；：！？）》】”’….,;:!?)")
_NO_LINE_END = frozenset("（(“‘[(")


def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    """按像素宽度对中英文文本执行自动换行，避免文字溢出卡片与避头标点孤立成行。"""
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for ch in paragraph:
            candidate = current + ch
            if font.size(candidate)[0] <= max_width or not current:
                current = candidate
            elif ch in _NO_LINE_START and len(current) >= 2:
                split_idx = len(current) - 1
                while split_idx > 1 and (
                    current[split_idx] in _NO_LINE_START
                    or current[split_idx - 1] in _NO_LINE_END
                ):
                    split_idx -= 1
                lines.append(current[:split_idx])
                current = current[split_idx:] + ch
            else:
                lines.append(current)
                current = ch
        if current:
            lines.append(current)
    return lines


def render_text_with_shadow(
    font: pygame.font.Font,
    text: str,
    color: tuple[int, int, int],
    shadow_color: tuple[int, int, int] = (15, 23, 42),
    offset: tuple[int, int] = (2, 2),
) -> pygame.Surface:
    """渲染带偏移投影的文字，提高在亮/暗背景上的可读性。"""
    fg = font.render(text, True, color)
    bg = font.render(text, True, shadow_color)
    out = pygame.Surface((fg.get_width() + abs(offset[0]), fg.get_height() + abs(offset[1])), pygame.SRCALPHA)
    out.blit(bg, (max(0, offset[0]), max(0, offset[1])))
    out.blit(fg, (max(0, -offset[0]), max(0, -offset[1])))
    return out

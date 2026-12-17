"""Level 8 (1P) & Level 3 (2P): Visual scale & stoichiometry balancing workshop (天平配平工坊)."""

import math
import random
from dataclasses import dataclass
from typing import Literal

import pygame

from chemical_continent.config import (
    COLOR_AMBER,
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    COLOR_WARNING,
    SCENE_BALANCE_1P,
    SCENE_BALANCE_2P,
    SCENE_ELEMENT_BATTLE_1P,
    SCENE_ELEMENT_BATTLE_2P,
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, render_formula, wrap_text
from chemical_continent.engine import Scene
from chemical_continent.ui import (
    ParticleSystem,
    ResultOverlay,
    ToastMessage,
    TopBar,
    UIButton,
    draw_rounded_card,
)


def compute_atom_counts(equation: dict, coeffs: list[int]) -> tuple[dict[str, int], dict[str, int]]:
    """根据各项系数计算左右两边的各元素原子总数。"""
    reactants = equation["reactants"]
    products = equation["products"]
    left_counts: dict[str, int] = {}
    right_counts: dict[str, int] = {}

    for idx, term in enumerate(reactants):
        c = coeffs[idx] if idx < len(coeffs) else 1
        for elem, cnt in term["atoms"].items():
            left_counts[elem] = left_counts.get(elem, 0) + cnt * c

    offset = len(reactants)
    for idx, term in enumerate(products):
        c = coeffs[offset + idx] if (offset + idx) < len(coeffs) else 1
        for elem, cnt in term["atoms"].items():
            right_counts[elem] = right_counts.get(elem, 0) + cnt * c

    return left_counts, right_counts


def check_balance_status(
    equation: dict,
    coeffs: list[int],
) -> Literal["unbalanced", "not_simplest", "balanced"]:
    """检查给定系数是否配平以及是否为最简整数比。"""
    expected_len = len(equation["reactants"]) + len(equation["products"])
    if len(coeffs) != expected_len or any(c < 1 for c in coeffs):
        return "unbalanced"

    left_counts, right_counts = compute_atom_counts(equation, coeffs)
    all_elems = set(left_counts) | set(right_counts)
    if any(left_counts.get(e, 0) != right_counts.get(e, 0) for e in all_elems):
        return "unbalanced"

    if math.gcd(*coeffs) > 1:
        return "not_simplest"
    return "balanced"


def format_balanced_equation(equation: dict, coeffs: list[int]) -> str:
    """将方程式及当前系数组合为可读化学方程式字符串。"""
    r_parts: list[str] = []
    for idx, term in enumerate(equation["reactants"]):
        c = coeffs[idx]
        r_parts.append(f"{c if c > 1 else ''}{term['formula']}")
    offset = len(equation["reactants"])
    p_parts: list[str] = []
    for idx, term in enumerate(equation["products"]):
        c = coeffs[offset + idx]
        p_parts.append(f"{c if c > 1 else ''}{term['formula']}")
    cond = equation.get("condition", "")
    arrow = f" =={cond}== " if cond else " = "
    return " + ".join(r_parts) + arrow + " + ".join(p_parts)


def _first_hint_message(equation: dict, coeffs: list[int]) -> str:
    status = check_balance_status(equation, coeffs)
    if status == "balanced":
        return "已配平为最简整数比！"
    if status == "not_simplest":
        g = math.gcd(*coeffs)
        return f"左右原子总数已相等！请把所有系数同时除以公约数 {g} 化为最简整数比。"
    left_counts, right_counts = compute_atom_counts(equation, coeffs)
    for elem in sorted(set(left_counts) | set(right_counts)):
        lv = left_counts.get(elem, 0)
        rv = right_counts.get(elem, 0)
        if lv != rv:
            lighter = "左边（反应物）" if lv < rv else "右边（生成物）"
            return f"教学提示：先观察 {elem} 原子（左 {lv} vs 右 {rv}），{lighter} 偏少，试着增大对应化学式的系数！"
    return "调整左右系数使天平保持水平。"


def _draw_balance_scale(
    screen: pygame.Surface,
    assets: AssetManager,
    rect: pygame.Rect,
    left_total: int,
    right_total: int,
    beam_angle_deg: float,
    status: Literal["unbalanced", "not_simplest", "balanced"],
    compact: bool = False,
) -> None:
    """绘制可视化物理天平，随左右原子总量差平滑倾斜。"""
    border_col = (
        COLOR_SUCCESS
        if status == "balanced"
        else (COLOR_WARNING if status == "not_simplest" else (147, 197, 253))
    )
    draw_rounded_card(screen, rect, (255, 255, 255, 232), border_col, radius=14, border_width=2)

    cx = rect.centerx
    base_y = rect.bottom - (14 if compact else 18)
    pivot_y = rect.y + (26 if compact else 36)

    # Stand & base
    pygame.draw.rect(screen, (71, 85, 105), (cx - 42, base_y, 84, 8), border_radius=4)
    pygame.draw.line(screen, (71, 85, 105), (cx, base_y), (cx, pivot_y), 5)

    arm_half = rect.width * (0.31 if compact else 0.30)
    rad = math.radians(beam_angle_deg)
    dx = math.cos(rad) * arm_half
    dy = math.sin(rad) * arm_half

    lx, ly = int(cx - dx), int(pivot_y - dy)
    rx, ry = int(cx + dx), int(pivot_y + dy)

    beam_col = COLOR_SUCCESS if status == "balanced" else (51, 65, 85)
    pygame.draw.line(screen, beam_col, (lx, ly), (rx, ry), 5)
    pygame.draw.circle(screen, beam_col, (cx, pivot_y), 7)

    drop_len = 21 if compact else 40
    pan_w = 104 if compact else 156
    pan_h = 24 if compact else 36
    lbl_font = assets.get_font(13 if compact else 16, bold=True)

    for px, py, total, side_lbl in (
        (lx, ly, left_total, "左总原子"),
        (rx, ry, right_total, "右总原子"),
    ):
        pygame.draw.line(screen, (100, 116, 139), (px, py), (px - pan_w // 4, py + drop_len), 2)
        pygame.draw.line(screen, (100, 116, 139), (px, py), (px + pan_w // 4, py + drop_len), 2)
        pan_rect = pygame.Rect(px - pan_w // 2, py + drop_len, pan_w, pan_h)
        pan_fill = (220, 252, 231) if status == "balanced" else (239, 246, 255)
        pan_border = COLOR_SUCCESS if status == "balanced" else COLOR_PRIMARY
        pygame.draw.rect(screen, pan_fill, pan_rect, border_radius=8)
        pygame.draw.rect(screen, pan_border, pan_rect, width=2, border_radius=8)
        txt = f"{total}" if compact else f"{side_lbl}: {total}"
        t_surf = lbl_font.render(txt, True, COLOR_TEXT_DARK)
        screen.blit(t_surf, t_surf.get_rect(center=pan_rect.center))

    if not compact:
        badge_txt = (
            "✓ 左右原子守恒且为最简比！"
            if status == "balanced"
            else ("! 原子数已平，请约简为最简比" if status == "not_simplest" else "调整下方系数使两侧原子数相等")
        )
        badge_col = (
            COLOR_SUCCESS
            if status == "balanced"
            else (COLOR_WARNING if status == "not_simplest" else COLOR_TEXT_MUTED)
        )
        b_surf = assets.get_font(14, bold=True).render(badge_txt, True, badge_col)
        screen.blit(b_surf, b_surf.get_rect(center=(cx, rect.y + 16)))


@dataclass
class _TermWidget:
    formula: str
    slot_idx: int
    card_rect: pygame.Rect
    minus_rect: pygame.Rect
    plus_rect: pygame.Rect


class BalanceEquationOnePlayerScene(Scene):
    """单人第 8 关：天平配平工坊（6 题，动态物理天平 + 原子计数 + 课堂讲评节奏）。"""

    QUESTION_COUNT = 6

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_BALANCE_1P)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 8 关 · 天平配平工坊")
        self.toast = ToastMessage()
        self.particles = ParticleSystem()
        self.equations: list[dict] = []
        self.eq_index = 0
        self.coeffs: list[int] = []
        self.selected_slot = 0
        self.score = 0
        self.hints_used = 0
        self.beam_angle = 0.0
        self.round_solved = False
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self.term_widgets: list[_TermWidget] = []
        self.arrow_center: tuple[int, int] = (400, 340)

        self.btn_reset = UIButton(pygame.Rect(40, 524, 134, 42), "重置系数 [R]", bg_color=(71, 85, 105), font_size=15)
        self.btn_hint = UIButton(pygame.Rect(188, 524, 134, 42), "教学提示 [H]", bg_color=COLOR_WARNING, font_size=15)
        self.btn_next = UIButton(pygame.Rect(596, 524, 164, 42), "下一题 [SPACE] →", bg_color=COLOR_SUCCESS, font_size=16)

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.toast.clear()
        self.particles.clear()
        all_eqs: list[dict] = list(self.assets.load_json("balance_equations.json"))
        self.equations = random.sample(all_eqs, min(self.QUESTION_COUNT, len(all_eqs)))
        self.eq_index = 0
        self.score = 0
        self.hints_used = 0
        self.finished = False
        self.overlay = None
        self._load_current_equation()

    @property
    def current_equation(self) -> dict:
        return self.equations[self.eq_index]

    def _load_current_equation(self) -> None:
        eq = self.current_equation
        term_count = len(eq["reactants"]) + len(eq["products"])
        self.coeffs = [1] * term_count
        self.selected_slot = 0
        self.round_solved = False
        self.beam_angle = self._target_angle()
        self.btn_next.text = "查看总结 [SPACE] →" if self.eq_index + 1 >= len(self.equations) else "下一题 [SPACE] →"
        self._layout_terms()

    def _layout_terms(self) -> None:
        eq = self.current_equation
        n_left = len(eq["reactants"])
        n_right = len(eq["products"])
        total = n_left + n_right

        card_w = 148 if total <= 3 else (124 if total == 4 else 108)
        plus_gap = 28 if total <= 4 else 20
        arrow_gap = 64 if total <= 4 else 52
        total_w = total * card_w + max(0, total - 2) * plus_gap + arrow_gap
        x = (SCREEN_WIDTH - total_w) // 2
        card_y = 290
        card_h = 148

        self.term_widgets = []
        for idx, term in enumerate(eq["reactants"]):
            rect = pygame.Rect(x, card_y, card_w, card_h)
            minus_r = pygame.Rect(x + 8, rect.bottom - 38, (card_w - 22) // 2, 30)
            plus_r = pygame.Rect(minus_r.right + 6, rect.bottom - 38, (card_w - 22) // 2, 30)
            self.term_widgets.append(_TermWidget(term["formula"], idx, rect, minus_r, plus_r))
            x += card_w + (plus_gap if idx + 1 < n_left else 0)

        self.arrow_center = (x + arrow_gap // 2, card_y + 62)
        x += arrow_gap

        for idx, term in enumerate(eq["products"]):
            slot = n_left + idx
            rect = pygame.Rect(x, card_y, card_w, card_h)
            minus_r = pygame.Rect(x + 8, rect.bottom - 38, (card_w - 22) // 2, 30)
            plus_r = pygame.Rect(minus_r.right + 6, rect.bottom - 38, (card_w - 22) // 2, 30)
            self.term_widgets.append(_TermWidget(term["formula"], slot, rect, minus_r, plus_r))
            x += card_w + (plus_gap if idx + 1 < n_right else 0)

    def _target_angle(self) -> float:
        left_counts, right_counts = compute_atom_counts(self.current_equation, self.coeffs)
        diff = sum(right_counts.values()) - sum(left_counts.values())
        return max(-14.0, min(14.0, diff * 1.9))

    def set_coeffs(self, coeffs: list[int]) -> Literal["unbalanced", "not_simplest", "balanced"]:
        """设置全部系数并检测配平状态（也供单元测试直接验证）。"""
        self.coeffs = [max(1, min(12, int(c))) for c in coeffs]
        return self._evaluate_after_change()

    def adjust_coeff(self, slot_idx: int, delta: int) -> Literal["unbalanced", "not_simplest", "balanced"]:
        """微调某一项系数 (+1 / -1) 并立即判定是否配平。"""
        if self.round_solved or self.finished or not (0 <= slot_idx < len(self.coeffs)):
            return check_balance_status(self.current_equation, self.coeffs)
        self.selected_slot = slot_idx
        self.coeffs[slot_idx] = max(1, min(12, self.coeffs[slot_idx] + delta))
        return self._evaluate_after_change()

    def _evaluate_after_change(self) -> Literal["unbalanced", "not_simplest", "balanced"]:
        status = check_balance_status(self.current_equation, self.coeffs)
        if status == "not_simplest":
            self.toast.show("两侧原子已相等！请化为最简整数比系数", COLOR_WARNING, 2.0)
        elif status == "balanced" and not self.round_solved:
            self.round_solved = True
            self.score += 20
            self.particles.emit_burst((SCREEN_WIDTH // 2, 160), COLOR_SUCCESS, count=24)
            self.toast.clear()
        return status

    def advance_equation(self) -> None:
        if not self.round_solved or self.finished:
            return
        if self.eq_index + 1 < len(self.equations):
            self.eq_index += 1
            self._load_current_equation()
        else:
            self._finish()

    def _finish(self) -> None:
        self.finished = True
        stars = 3 if self.hints_used <= 1 else (2 if self.hints_used <= 3 else 1)
        self.state.record_result(SCENE_BALANCE_1P, self.score, stars, True)
        self.overlay = ResultOverlay(
            title="天平配平全部通关！",
            subtitle=f"完成 {len(self.equations)} 道经典化学方程式配平，使用提示 {self.hints_used} 次",
            score_line=f"最终得分：{self.score} 分",
            success=True,
            stars=stars,
            next_scene=SCENE_ELEMENT_BATTLE_1P,
            back_scene=SCENE_LEVEL_SELECT_1P,
            menu_scene=SCENE_MAIN_MENU,
        )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_1P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_BALANCE_1P
                if action == "next":
                    return SCENE_ELEMENT_BATTLE_1P
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if self.round_solved:
                if self.btn_next.handle_event(event) or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)
                ):
                    self.advance_equation()
                continue

            if self.btn_reset.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_r):
                self.set_coeffs([1] * len(self.coeffs))
                self.toast.show("已重置所有系数为 1", COLOR_PRIMARY, 1.2)
                continue

            if self.btn_hint.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_h):
                self.hints_used += 1
                self.toast.show(_first_hint_message(self.current_equation, self.coeffs), COLOR_WARNING, 3.0)
                continue

            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self.selected_slot = (self.selected_slot - 1) % len(self.coeffs)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.selected_slot = (self.selected_slot + 1) % len(self.coeffs)
                elif event.key in (pygame.K_UP, pygame.K_w):
                    self.adjust_coeff(self.selected_slot, 1)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.adjust_coeff(self.selected_slot, -1)
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    new_val = event.key - pygame.K_0
                    self.coeffs[self.selected_slot] = new_val
                    self._evaluate_after_change()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for tw in self.term_widgets:
                    if tw.minus_rect.collidepoint(event.pos):
                        self.adjust_coeff(tw.slot_idx, -1)
                        break
                    if tw.plus_rect.collidepoint(event.pos):
                        self.adjust_coeff(tw.slot_idx, 1)
                        break
                    if tw.card_rect.collidepoint(event.pos):
                        self.selected_slot = tw.slot_idx
                        break
        return None

    def update(self, dt: float) -> str | None:
        self.toast.update(dt)
        self.particles.update(dt)
        target = self._target_angle()
        self.beam_angle += (target - self.beam_angle) * min(1.0, dt * 8.0)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        eq = self.current_equation
        status = check_balance_status(eq, self.coeffs)
        left_counts, right_counts = compute_atom_counts(eq, self.coeffs)

        scale_rect = pygame.Rect(110, 64, 580, 142)
        _draw_balance_scale(
            screen,
            self.assets,
            scale_rect,
            sum(left_counts.values()),
            sum(right_counts.values()),
            self.beam_angle,
            status,
            compact=False,
        )

        # Per-element comparison pills
        elems = sorted(set(left_counts) | set(right_counts))
        pill_w = min(172, (SCREEN_WIDTH - 80 - max(0, len(elems) - 1) * 12) // max(1, len(elems)))
        total_pw = len(elems) * pill_w + max(0, len(elems) - 1) * 12
        px = (SCREEN_WIDTH - total_pw) // 2
        pill_font = self.assets.get_font(15, bold=True)
        for elem in elems:
            lv = left_counts.get(elem, 0)
            rv = right_counts.get(elem, 0)
            eq_ok = lv == rv
            pr = pygame.Rect(px, 216, pill_w, 34)
            fill = (220, 252, 231, 240) if eq_ok else (254, 226, 226, 240)
            border = COLOR_SUCCESS if eq_ok else COLOR_DANGER
            fg = COLOR_SUCCESS if eq_ok else COLOR_DANGER
            draw_rounded_card(screen, pr, fill, border, radius=10, border_width=2, shadow=False)
            txt = f"✓ {elem}: {lv} = {rv}" if eq_ok else f"{elem}: 左 {lv} | 右 {rv}"
            ps = pill_font.render(txt, True, fg)
            screen.blit(ps, ps.get_rect(center=pr.center))
            px += pill_w + 12

        # Equation workbench container
        bench_rect = pygame.Rect(24, 256, SCREEN_WIDTH - 48, 196)
        draw_rounded_card(screen, bench_rect, (255, 255, 255, 226), (148, 163, 184), radius=16)

        cat_surf = self.assets.get_font(14, bold=True).render(f"反应类型：{eq['category']}", True, COLOR_PRIMARY)
        screen.blit(cat_surf, (bench_rect.x + 16, bench_rect.y + 8))

        mouse_pos = pygame.mouse.get_pos()
        coeff_font = self.assets.get_font(22, bold=True)
        btn_font = self.assets.get_font(18, bold=True)
        sym_font = self.assets.get_font(26, bold=True)

        n_left = len(eq["reactants"])
        for idx, tw in enumerate(self.term_widgets):
            r = tw.card_rect
            selected = not self.round_solved and self.selected_slot == tw.slot_idx
            border = COLOR_SUCCESS if self.round_solved else (COLOR_PRIMARY if selected else (148, 163, 184))
            draw_rounded_card(
                screen,
                r,
                (239, 246, 255) if selected else (248, 250, 252),
                border,
                radius=12,
                border_width=3 if selected else 2,
                shadow=False,
            )

            # Coefficient pill at top
            c_val = self.coeffs[tw.slot_idx]
            c_box = pygame.Rect(r.centerx - 24, r.y + 8, 48, 32)
            pygame.draw.rect(screen, COLOR_SUCCESS if self.round_solved else COLOR_PRIMARY, c_box, border_radius=8)
            cs = coeff_font.render(str(c_val), True, COLOR_TEXT_LIGHT)
            screen.blit(cs, cs.get_rect(center=c_box.center))

            # Formula
            f_size = 24 if r.width >= 130 else 20
            f_surf = render_formula(self.assets, tw.formula, f_size, COLOR_TEXT_DARK, bold=True)
            while f_surf.get_width() > r.width - 14 and f_size > 14:
                f_size -= 2
                f_surf = render_formula(self.assets, tw.formula, f_size, COLOR_TEXT_DARK, bold=True)
            screen.blit(f_surf, f_surf.get_rect(center=(r.centerx, r.y + 74)))

            # - / + buttons
            for br, sym, col in ((tw.minus_rect, "-", (100, 116, 139)), (tw.plus_rect, "+", COLOR_PRIMARY)):
                hov = not self.round_solved and br.collidepoint(mouse_pos)
                b_fill = (148, 163, 184) if self.round_solved else (tuple(min(255, c + 24) for c in col) if hov else col)
                pygame.draw.rect(screen, b_fill, br, border_radius=6)
                bs = btn_font.render(sym, True, COLOR_TEXT_LIGHT)
                screen.blit(bs, bs.get_rect(center=br.center))

            # '+' separator between terms on same side
            if idx + 1 < n_left or (idx >= n_left and idx + 1 < len(self.term_widgets)):
                next_tw = self.term_widgets[idx + 1]
                plus_x = (r.right + next_tw.card_rect.left) // 2
                ps = sym_font.render("+", True, COLOR_TEXT_MUTED)
                screen.blit(ps, ps.get_rect(center=(plus_x, r.y + 74)))

        # Arrow + condition
        ax, ay = self.arrow_center
        pygame.draw.line(screen, COLOR_TEXT_DARK, (ax - 22, ay), (ax + 16, ay), 3)
        pygame.draw.polygon(screen, COLOR_TEXT_DARK, [(ax + 22, ay), (ax + 12, ay - 6), (ax + 12, ay + 6)])
        if eq.get("condition"):
            cond_surf = render_formula(self.assets, eq["condition"], 14, COLOR_WARNING, bold=True)
            screen.blit(cond_surf, cond_surf.get_rect(center=(ax, ay - 16)))

        # Bottom control / explanation area
        bottom_rect = pygame.Rect(24, 462, SCREEN_WIDTH - 48, 122)
        draw_rounded_card(
            screen,
            bottom_rect,
            (240, 253, 244, 242) if self.round_solved else (255, 255, 255, 236),
            COLOR_SUCCESS if self.round_solved else (148, 163, 184),
            radius=14,
        )
        if self.round_solved:
            eq_str = format_balanced_equation(eq, self.coeffs)
            eq_surf = render_formula(self.assets, f"配平结果：{eq_str}", 19, COLOR_SUCCESS, bold=True)
            screen.blit(eq_surf, (bottom_rect.x + 18, bottom_rect.y + 12))
            exp_font = self.assets.get_font(15)
            lines = wrap_text(exp_font, eq["explanation"], self.btn_next.rect.left - bottom_rect.x - 32)
            ey = bottom_rect.y + 48
            for line in lines[:3]:
                screen.blit(exp_font.render(line, True, COLOR_TEXT_DARK), (bottom_rect.x + 18, ey))
                ey += 22
            self.btn_next.render(screen, self.assets, mouse_pos)
        else:
            info_surf = self.assets.get_font(16, bold=True).render(
                "操作方式：点击 +/- 按钮，或用键盘 [←/→] 切换位置、[↑/↓] 或数字键 [1~9] 修改系数",
                True,
                COLOR_TEXT_DARK,
            )
            screen.blit(info_surf, (bottom_rect.x + 18, bottom_rect.y + 18))
            self.btn_reset.render(screen, self.assets, mouse_pos)
            self.btn_hint.render(screen, self.assets, mouse_pos)

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"第 {self.eq_index + 1}/{len(self.equations)} 题",
        )
        self.toast.render(screen, self.assets, y=542)
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)


@dataclass
class _SideBalanceState:
    score: int = 0
    coeffs: list[int] = None  # type: ignore[assignment]
    selected_slot: int = 0
    beam_angle: float = 0.0
    widgets: list[_TermWidget] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.coeffs is None:
            self.coeffs = []
        if self.widgets is None:
            self.widgets = []


class BalanceEquationTwoPlayerScene(Scene):
    """双人对战第 3 关：天平配平双人竞速（5 轮同题抢平，支持 P1 A/D/W/S & P2 方向键 + 点击）。"""

    ROUNDS = 5

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_BALANCE_2P)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("双人第 3 关 · 天平配平竞速")
        self.particles = ParticleSystem()
        self.equations: list[dict] = []
        self.eq_index = 0
        self.sides: list[_SideBalanceState] = [_SideBalanceState(), _SideBalanceState()]
        self.round_winner: int | None = None
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self.btn_next = UIButton(pygame.Rect(310, 534, 180, 42), "下一题 [SPACE] →", bg_color=COLOR_SUCCESS, font_size=16)

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.particles.clear()
        all_eqs: list[dict] = [
            eq
            for eq in self.assets.load_json("balance_equations.json")
            if len(eq["reactants"]) + len(eq["products"]) <= 4
        ]
        self.equations = random.sample(all_eqs, min(self.ROUNDS, len(all_eqs)))
        self.eq_index = 0
        self.sides = [_SideBalanceState(), _SideBalanceState()]
        self.finished = False
        self.overlay = None
        self._setup_round()

    @property
    def current_equation(self) -> dict:
        return self.equations[self.eq_index]

    def _setup_round(self) -> None:
        eq = self.current_equation
        term_count = len(eq["reactants"]) + len(eq["products"])
        self.round_winner = None
        self.btn_next.text = "查看总结 [SPACE] →" if self.eq_index + 1 >= len(self.equations) else "下一题 [SPACE] →"
        for side_idx in (0, 1):
            st = self.sides[side_idx]
            st.coeffs = [1] * term_count
            st.selected_slot = 0
            st.beam_angle = self._target_angle(side_idx)
            st.widgets = self._layout_side_widgets(side_idx, eq)

    def _layout_side_widgets(self, side_idx: int, eq: dict) -> list[_TermWidget]:
        x_base = 12 if side_idx == 0 else 412
        panel_w = 376
        widgets: list[_TermWidget] = []

        # Row 1: reactants (y = 228..330)
        n_r = len(eq["reactants"])
        r_w = 152 if n_r == 2 else 188
        r_gap = 28
        rx = x_base + (panel_w - (n_r * r_w + max(0, n_r - 1) * r_gap)) // 2
        for idx, term in enumerate(eq["reactants"]):
            rect = pygame.Rect(rx, 228, r_w, 102)
            minus_r = pygame.Rect(rx + 8, rect.bottom - 32, (r_w - 22) // 2, 26)
            plus_r = pygame.Rect(minus_r.right + 6, rect.bottom - 32, (r_w - 22) // 2, 26)
            widgets.append(_TermWidget(term["formula"], idx, rect, minus_r, plus_r))
            rx += r_w + r_gap

        # Row 2: products (y = 358..460)
        n_p = len(eq["products"])
        p_w = 152 if n_p == 2 else 188
        px = x_base + (panel_w - (n_p * p_w + max(0, n_p - 1) * r_gap)) // 2
        offset = len(eq["reactants"])
        for idx, term in enumerate(eq["products"]):
            rect = pygame.Rect(px, 358, p_w, 102)
            minus_r = pygame.Rect(px + 8, rect.bottom - 32, (p_w - 22) // 2, 26)
            plus_r = pygame.Rect(minus_r.right + 6, rect.bottom - 32, (p_w - 22) // 2, 26)
            widgets.append(_TermWidget(term["formula"], offset + idx, rect, minus_r, plus_r))
            px += p_w + r_gap

        return widgets

    def _target_angle(self, side_idx: int) -> float:
        left_counts, right_counts = compute_atom_counts(self.current_equation, self.sides[side_idx].coeffs)
        diff = sum(right_counts.values()) - sum(left_counts.values())
        return max(-12.0, min(12.0, diff * 1.8))

    def adjust_side_coeff(
        self,
        side_idx: int,
        slot_idx: int,
        delta: int,
    ) -> Literal["unbalanced", "not_simplest", "balanced"]:
        st = self.sides[side_idx]
        if self.finished or self.round_winner is not None or not (0 <= slot_idx < len(st.coeffs)):
            return check_balance_status(self.current_equation, st.coeffs)
        st.selected_slot = slot_idx
        st.coeffs[slot_idx] = max(1, min(12, st.coeffs[slot_idx] + delta))
        status = check_balance_status(self.current_equation, st.coeffs)
        if status == "balanced":
            self.round_winner = side_idx
            st.score += 1
            cx = 200 if side_idx == 0 else 600
            self.particles.emit_burst((cx, 150), COLOR_SUCCESS, count=24)
        return status

    def advance_round(self) -> None:
        if self.round_winner is None or self.finished:
            return
        if self.eq_index + 1 < len(self.equations):
            self.eq_index += 1
            self._setup_round()
        else:
            self._finish()

    def _finish(self) -> None:
        self.finished = True
        p1, p2 = self.sides[0].score, self.sides[1].score
        self.state.record_result(SCENE_BALANCE_2P, max(p1, p2) * 10, 3 if max(p1, p2) >= 3 else 1, True)
        if p1 > p2:
            title = "玩家 1 配平竞速获胜！"
        elif p2 > p1:
            title = "玩家 2 配平竞速获胜！"
        else:
            title = "双人势均力敌 · 平局！"
        self.overlay = ResultOverlay(
            title=title,
            subtitle="5 道方程式天平配平对抗结束！",
            score_line=f"玩家 1: {p1} 分   VS   玩家 2: {p2} 分",
            success=True,
            stars=0,
            next_scene=SCENE_ELEMENT_BATTLE_2P,
            back_scene=SCENE_LEVEL_SELECT_2P,
            menu_scene=SCENE_MAIN_MENU,
        )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_2P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_BALANCE_2P
                if action == "next":
                    return SCENE_ELEMENT_BATTLE_2P
                if action == "back":
                    return SCENE_LEVEL_SELECT_2P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_2P

            if self.round_winner is not None:
                if self.btn_next.handle_event(event) or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)
                ):
                    self.advance_round()
                continue

            if event.type == pygame.KEYDOWN:
                n_terms = len(self.sides[0].coeffs)
                if event.key == pygame.K_a:
                    self.sides[0].selected_slot = (self.sides[0].selected_slot - 1) % n_terms
                elif event.key == pygame.K_d:
                    self.sides[0].selected_slot = (self.sides[0].selected_slot + 1) % n_terms
                elif event.key == pygame.K_w:
                    self.adjust_side_coeff(0, self.sides[0].selected_slot, 1)
                elif event.key == pygame.K_s:
                    self.adjust_side_coeff(0, self.sides[0].selected_slot, -1)
                elif event.key == pygame.K_LEFT:
                    self.sides[1].selected_slot = (self.sides[1].selected_slot - 1) % n_terms
                elif event.key == pygame.K_RIGHT:
                    self.sides[1].selected_slot = (self.sides[1].selected_slot + 1) % n_terms
                elif event.key == pygame.K_UP:
                    self.adjust_side_coeff(1, self.sides[1].selected_slot, 1)
                elif event.key == pygame.K_DOWN:
                    self.adjust_side_coeff(1, self.sides[1].selected_slot, -1)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for side_idx in (0, 1):
                    for tw in self.sides[side_idx].widgets:
                        if tw.minus_rect.collidepoint(event.pos):
                            self.adjust_side_coeff(side_idx, tw.slot_idx, -1)
                            break
                        if tw.plus_rect.collidepoint(event.pos):
                            self.adjust_side_coeff(side_idx, tw.slot_idx, 1)
                            break
                        if tw.card_rect.collidepoint(event.pos):
                            self.sides[side_idx].selected_slot = tw.slot_idx
                            break
        return None

    def update(self, dt: float) -> str | None:
        self.particles.update(dt)
        for side_idx in (0, 1):
            target = self._target_angle(side_idx)
            self.sides[side_idx].beam_angle += (target - self.sides[side_idx].beam_angle) * min(1.0, dt * 8.0)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))
        pygame.draw.line(screen, (30, 41, 59), (400, 56), (400, 466), 4)

        eq = self.current_equation
        hdr_font = self.assets.get_font(16, bold=True)
        pill_font = self.assets.get_font(13, bold=True)
        coeff_font = self.assets.get_font(18, bold=True)
        btn_font = self.assets.get_font(16, bold=True)
        hint_font = self.assets.get_font(13)
        mouse_pos = pygame.mouse.get_pos()

        for side_idx, st in enumerate(self.sides):
            x_base = 12 if side_idx == 0 else 412
            hdr_rect = pygame.Rect(x_base, 64, 376, 30)
            draw_rounded_card(screen, hdr_rect, (255, 255, 255, 232), COLOR_PRIMARY, radius=10, shadow=False)
            p_lbl = f"玩家 {side_idx + 1} · 得分: {st.score}"
            screen.blit(hdr_font.render(p_lbl, True, COLOR_TEXT_DARK), (hdr_rect.x + 12, hdr_rect.y + 5))
            status = check_balance_status(eq, st.coeffs)
            st_lbl = "已配平!" if status == "balanced" else ("请约简!" if status == "not_simplest" else "配平中")
            st_col = COLOR_SUCCESS if status == "balanced" else (COLOR_WARNING if status == "not_simplest" else COLOR_TEXT_MUTED)
            st_surf = hdr_font.render(st_lbl, True, st_col)
            screen.blit(st_surf, (hdr_rect.right - st_surf.get_width() - 12, hdr_rect.y + 5))

            left_counts, right_counts = compute_atom_counts(eq, st.coeffs)
            _draw_balance_scale(
                screen,
                self.assets,
                pygame.Rect(x_base, 100, 376, 76),
                sum(left_counts.values()),
                sum(right_counts.values()),
                st.beam_angle,
                status,
                compact=True,
            )

            elems = sorted(set(left_counts) | set(right_counts))
            pw = min(114, (376 - max(0, len(elems) - 1) * 6) // max(1, len(elems)))
            px = x_base + (376 - (len(elems) * pw + max(0, len(elems) - 1) * 6)) // 2
            for elem in elems:
                lv = left_counts.get(elem, 0)
                rv = right_counts.get(elem, 0)
                ok = lv == rv
                pr = pygame.Rect(px, 184, pw, 28)
                draw_rounded_card(
                    screen,
                    pr,
                    (220, 252, 231) if ok else (254, 226, 226),
                    COLOR_SUCCESS if ok else COLOR_DANGER,
                    radius=8,
                    border_width=1,
                    shadow=False,
                )
                ps = pill_font.render(f"{elem}: {lv}/{rv}", True, COLOR_SUCCESS if ok else COLOR_DANGER)
                screen.blit(ps, ps.get_rect(center=pr.center))
                px += pw + 6

            # Row divider arrow
            cond_txt = f"↓  {eq['condition']}  ↓" if eq.get("condition") else "↓  生成  ↓"
            cond_surf = render_formula(self.assets, cond_txt, 14, COLOR_AMBER if eq.get("condition") else COLOR_TEXT_DARK, bold=True)
            screen.blit(cond_surf, cond_surf.get_rect(center=(x_base + 188, 344)))

            for tw in st.widgets:
                r = tw.card_rect
                sel = self.round_winner is None and st.selected_slot == tw.slot_idx
                border = COLOR_SUCCESS if self.round_winner == side_idx else (COLOR_PRIMARY if sel else (148, 163, 184))
                draw_rounded_card(
                    screen,
                    r,
                    (239, 246, 255) if sel else (255, 255, 255, 242),
                    border,
                    radius=10,
                    border_width=3 if sel else 2,
                    shadow=False,
                )
                c_box = pygame.Rect(r.x + 10, r.y + 10, 34, 30)
                pygame.draw.rect(screen, COLOR_PRIMARY, c_box, border_radius=6)
                cs = coeff_font.render(str(st.coeffs[tw.slot_idx]), True, COLOR_TEXT_LIGHT)
                screen.blit(cs, cs.get_rect(center=c_box.center))

                f_surf = render_formula(self.assets, tw.formula, 19, COLOR_TEXT_DARK, bold=True)
                while f_surf.get_width() > r.width - 56:
                    f_surf = pygame.transform.smoothscale(
                        f_surf,
                        (max(10, int(f_surf.get_width() * 0.88)), max(10, int(f_surf.get_height() * 0.88))),
                    )
                screen.blit(f_surf, f_surf.get_rect(midleft=(c_box.right + 10, c_box.centery)))

                for br, sym, col in ((tw.minus_rect, "-", (100, 116, 139)), (tw.plus_rect, "+", COLOR_PRIMARY)):
                    hov = self.round_winner is None and br.collidepoint(mouse_pos)
                    b_fill = (148, 163, 184) if self.round_winner is not None else (tuple(min(255, c + 24) for c in col) if hov else col)
                    pygame.draw.rect(screen, b_fill, br, border_radius=6)
                    bs = btn_font.render(sym, True, COLOR_TEXT_LIGHT)
                    screen.blit(bs, bs.get_rect(center=br.center))

        # Bottom banner
        bottom_rect = pygame.Rect(16, 474, SCREEN_WIDTH - 32, 114)
        if self.round_winner is not None:
            draw_rounded_card(screen, bottom_rect, (240, 253, 244, 245), COLOR_SUCCESS, radius=14, border_width=2)
            win_coeffs = self.sides[self.round_winner].coeffs
            title_txt = f"玩家 {self.round_winner + 1} 率先配平！ {format_balanced_equation(eq, win_coeffs)}"
            t_surf = render_formula(self.assets, title_txt, 18, COLOR_SUCCESS, bold=True)
            screen.blit(t_surf, t_surf.get_rect(center=(bottom_rect.centerx, bottom_rect.y + 20)))
            exp_surf = hint_font.render(eq["explanation"], True, COLOR_TEXT_DARK)
            screen.blit(exp_surf, exp_surf.get_rect(center=(bottom_rect.centerx, bottom_rect.y + 44)))
            self.btn_next.render(screen, self.assets, mouse_pos)
        else:
            draw_rounded_card(screen, bottom_rect, (255, 255, 255, 232), (148, 163, 184), radius=14)
            p1_h = hint_font.render("玩家 1: [A/D] 选槽位  [W/S] 增减系数  （或点击上方 +/-）", True, COLOR_PRIMARY)
            p2_h = hint_font.render("玩家 2: [←/→] 选槽位  [↑/↓] 增减系数  （或点击上方 +/-）", True, COLOR_WARNING)
            goal_h = self.assets.get_font(15, bold=True).render(
                "率先把当前化学方程式配平为最简整数比的一方赢得本轮！",
                True,
                COLOR_TEXT_DARK,
            )
            screen.blit(goal_h, goal_h.get_rect(center=(bottom_rect.centerx, bottom_rect.y + 24)))
            screen.blit(p1_h, p1_h.get_rect(center=(bottom_rect.centerx, bottom_rect.y + 56)))
            screen.blit(p2_h, p2_h.get_rect(center=(bottom_rect.centerx, bottom_rect.y + 84)))

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"P1 {self.sides[0].score} : {self.sides[1].score} P2",
            extra_text=f"第 {self.eq_index + 1}/{len(self.equations)} 题",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

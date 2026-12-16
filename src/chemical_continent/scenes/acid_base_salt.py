"""Level 4 (1P): Acid-Base-Salt-Oxide classification 3x3 grid game (发现酸碱盐)."""

import random
from dataclasses import dataclass

import pygame

from chemical_continent.config import (
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    SCENE_ACID_BASE_SALT,
    SCENE_LEVEL_SELECT_1P,
    SCENE_MAIN_MENU,
    SCENE_QA_1P,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, render_formula
from chemical_continent.engine import Scene
from chemical_continent.ui import (
    ParticleSystem,
    ResultOverlay,
    ToastMessage,
    TopBar,
    draw_rounded_card,
)

_SUBSTANCES: dict[str, tuple[str, ...]] = {
    "金属氧化物": ("Fe2O3", "Al2O3", "CuO", "ZnO", "BaO", "Fe3O4", "Cu2O"),
    "非金属氧化物": ("CO2", "SO2", "NO2", "P2O5", "CO", "SO3"),
    "酸": ("H2SO4", "HCl", "HNO3", "H3PO4", "H2CO3"),
    "碱": ("NaOH", "KOH", "NH3·H2O", "Ca(OH)2", "Ba(OH)2"),
    "盐": ("NaCl", "K2CO3", "CaCl2", "MgCl2", "MgSO4", "CuSO4"),
}

_CATEGORIES: tuple[str, ...] = ("金属氧化物", "非金属氧化物", "酸", "碱", "盐")

_SUBSTANCE_CATEGORY: dict[str, str] = {
    sub: cat for cat, items in _SUBSTANCES.items() for sub in items
}


@dataclass
class GridCell:
    text: str
    rect: pygame.Rect
    is_center: bool = False
    clicked: bool = False
    is_correct: bool | None = None


class AcidBaseSaltScene(Scene):
    """第 4 关：在九宫格中找出与中央物质类别相同的 4 个化学式，共 5 轮。"""

    ROUND_DELAY = 0.65

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_ACID_BASE_SALT)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 4 关 · 发现酸碱盐")
        self.toast = ToastMessage()
        self.particles = ParticleSystem()
        self.round_index = 0
        self.score = 0
        self.mistakes = 0
        self.cells: list[GridCell] = []
        self.round_transition_timer: float | None = None
        self.finished = False
        self.overlay: ResultOverlay | None = None

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.toast.clear()
        self.particles.clear()
        self.round_index = 0
        self.score = 0
        self.mistakes = 0
        self.round_transition_timer = None
        self.finished = False
        self.overlay = None
        self._build_round()

    def _build_round(self) -> None:
        current_category = _CATEGORIES[self.round_index]
        chosen = random.sample(_SUBSTANCES[current_category], 4)
        other_pool = [
            sub
            for cat in _CATEGORIES
            if cat != current_category
            for sub in _SUBSTANCES[cat]
        ]
        distractors = random.sample(other_pool, 4)
        items = chosen + distractors
        random.shuffle(items)

        self.cells = []
        cell_w, cell_h = 152, 118
        gap_x, gap_y = 22, 18
        start_x = (SCREEN_WIDTH - (3 * cell_w + 2 * gap_x)) // 2
        start_y = 128

        idx_iter = iter(items)
        for row in range(3):
            for col in range(3):
                rect = pygame.Rect(
                    start_x + col * (cell_w + gap_x),
                    start_y + row * (cell_h + gap_y),
                    cell_w,
                    cell_h,
                )
                if row == 1 and col == 1:
                    self.cells.append(GridCell(text=current_category, rect=rect, is_center=True))
                else:
                    self.cells.append(GridCell(text=next(idx_iter), rect=rect, is_center=False))

    @property
    def current_category(self) -> str:
        return _CATEGORIES[self.round_index]

    def click_cell(self, cell: GridCell) -> bool:
        """响应点击格子；若全部 4 个同类物质已找齐则进入短暂结算停顿。"""
        if self.finished or self.round_transition_timer is not None:
            return False
        if cell.is_center or cell.clicked:
            return False

        cell.clicked = True
        actual_cat = _SUBSTANCE_CATEGORY[cell.text]
        if actual_cat == self.current_category:
            cell.is_correct = True
            self.score += 10
            self.particles.emit_burst(cell.rect.center, COLOR_SUCCESS, count=14)
            self.toast.show(f"正确！{cell.text} 属于 {self.current_category}", COLOR_SUCCESS, 1.3)
        else:
            cell.is_correct = False
            self.mistakes += 1
            self.score = max(0, self.score - 3)
            self.particles.emit_burst(cell.rect.center, COLOR_DANGER, count=10)
            self.toast.show(f"选错了：{cell.text} 属于 {actual_cat}", COLOR_DANGER, 1.8)

        targets = [
            c
            for c in self.cells
            if not c.is_center and _SUBSTANCE_CATEGORY[c.text] == self.current_category
        ]
        if all(c.clicked for c in targets):
            self.round_transition_timer = self.ROUND_DELAY

        return bool(cell.is_correct)

    def _advance_or_finish(self) -> None:
        self.round_transition_timer = None
        if self.round_index + 1 < len(_CATEGORIES):
            self.round_index += 1
            self._build_round()
        else:
            self.finished = True
            stars = 3 if self.mistakes <= 1 else (2 if self.mistakes <= 4 else 1)
            self.state.record_result(SCENE_ACID_BASE_SALT, self.score, stars, True)
            self.overlay = ResultOverlay(
                title="酸碱盐分类全部通关！",
                subtitle=f"完成 5 大常见物质类别辨析，失误 {self.mistakes} 次",
                score_line=f"最终得分：{self.score} 分",
                success=True,
                stars=stars,
                next_scene=SCENE_QA_1P,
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
                    return SCENE_ACID_BASE_SALT
                if action == "next":
                    return SCENE_QA_1P
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for cell in self.cells:
                    if not cell.is_center and not cell.clicked and cell.rect.collidepoint(event.pos):
                        self.click_cell(cell)
                        break
        return None

    def update(self, dt: float) -> str | None:
        self.toast.update(dt)
        self.particles.update(dt)
        if self.round_transition_timer is not None:
            self.round_transition_timer -= dt
            if self.round_transition_timer <= 0.0:
                self._advance_or_finish()
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        hint_rect = pygame.Rect(140, 72, 520, 38)
        draw_rounded_card(screen, hint_rect, (255, 255, 255, 232), (147, 197, 253), radius=12)
        found_cnt = sum(
            1
            for c in self.cells
            if not c.is_center and c.clicked and c.is_correct
        )
        hint_surf = self.assets.get_font(16, bold=True).render(
            f"请找出周围 4 个属于「{self.current_category}」的物质（已找到 {found_cnt}/4）",
            True,
            COLOR_TEXT_DARK,
        )
        screen.blit(hint_surf, hint_surf.get_rect(center=hint_rect.center))

        mouse_pos = pygame.mouse.get_pos()
        center_font = self.assets.get_font(22, bold=True)
        sub_font = self.assets.get_font(13)

        for cell in self.cells:
            r = cell.rect
            if cell.is_center:
                draw_rounded_card(screen, r, COLOR_PRIMARY, (30, 58, 138), radius=14, border_width=3)
                t_surf = center_font.render(cell.text, True, COLOR_TEXT_LIGHT)
                screen.blit(t_surf, t_surf.get_rect(center=(r.centerx, r.centery - 10)))
                rnd_surf = sub_font.render(f"第 {self.round_index + 1}/5 轮", True, (219, 234, 254))
                screen.blit(rnd_surf, rnd_surf.get_rect(center=(r.centerx, r.centery + 22)))
                continue

            hovered = not cell.clicked and r.collidepoint(mouse_pos)
            if cell.clicked:
                fill = (220, 252, 231) if cell.is_correct else (254, 226, 226)
                border = COLOR_SUCCESS if cell.is_correct else COLOR_DANGER
                fg = COLOR_SUCCESS if cell.is_correct else COLOR_DANGER
            else:
                fill = (239, 246, 255) if hovered else (255, 255, 255, 242)
                border = COLOR_PRIMARY if hovered else (148, 163, 184)
                fg = COLOR_TEXT_DARK

            draw_rect = r.move(0, -2) if hovered else r
            draw_rounded_card(screen, draw_rect, fill, border, radius=14, border_width=2)
            formula_surf = render_formula(self.assets, cell.text, 26, fg, bold=True)
            screen.blit(formula_surf, formula_surf.get_rect(center=draw_rect.center))
            if cell.clicked:
                cat_lbl = sub_font.render(_SUBSTANCE_CATEGORY[cell.text], True, fg)
                screen.blit(cat_lbl, cat_lbl.get_rect(center=(draw_rect.centerx, draw_rect.bottom - 16)))

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"轮次: {self.round_index + 1}/{len(_CATEGORIES)}",
        )
        self.toast.render(screen, self.assets, y=545)
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

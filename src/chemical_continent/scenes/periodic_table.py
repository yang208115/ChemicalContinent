"""Level 1 (1P): Periodic Table placement game (元素请就位)."""

import random
from dataclasses import dataclass

import pygame

from chemical_continent.config import (
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    SCENE_ELEMENT_CLASSIFY,
    SCENE_LEVEL_SELECT_1P,
    SCENE_MAIN_MENU,
    SCENE_PERIODIC_TABLE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState
from chemical_continent.engine import Scene
from chemical_continent.ui import (
    ParticleSystem,
    ResultOverlay,
    ToastMessage,
    TopBar,
    draw_rounded_card,
)

# (atomic_number, symbol, name_zh, row_1_to_3, col_0_to_7, category, prefilled)
_PERIODIC_SPEC: tuple[tuple[int, str, str, int, int, str, bool], ...] = (
    (1, "H", "氢", 0, 0, "nonmetal", False),
    (2, "He", "氦", 0, 7, "noble", False),
    (3, "Li", "锂", 1, 0, "metal", True),
    (4, "Be", "铍", 1, 1, "metal", True),
    (5, "B", "硼", 1, 2, "nonmetal", True),
    (6, "C", "碳", 1, 3, "nonmetal", False),
    (7, "N", "氮", 1, 4, "nonmetal", False),
    (8, "O", "氧", 1, 5, "nonmetal", False),
    (9, "F", "氟", 1, 6, "nonmetal", True),
    (10, "Ne", "氖", 1, 7, "noble", True),
    (11, "Na", "钠", 2, 0, "metal", False),
    (12, "Mg", "镁", 2, 1, "metal", False),
    (13, "Al", "铝", 2, 2, "metal", True),
    (14, "Si", "硅", 2, 3, "nonmetal", False),
    (15, "P", "磷", 2, 4, "nonmetal", True),
    (16, "S", "硫", 2, 5, "nonmetal", False),
    (17, "Cl", "氯", 2, 6, "nonmetal", False),
    (18, "Ar", "氩", 2, 7, "noble", False),
)

_CATEGORY_COLORS: dict[str, tuple[int, int, int]] = {
    "metal": (219, 234, 254),
    "nonmetal": (220, 252, 231),
    "noble": (254, 243, 199),
}


@dataclass
class TableSlot:
    atomic_number: int
    symbol: str
    name_zh: str
    category: str
    rect: pygame.Rect
    prefilled: bool
    filled: bool


@dataclass
class DraggableTile:
    atomic_number: int
    symbol: str
    name_zh: str
    category: str
    rect: pygame.Rect
    home_pos: tuple[int, int]
    placed: bool = False
    dragging: bool = False
    drag_offset: tuple[int, int] = (0, 0)


class PeriodicTableScene(Scene):
    """第 1 关：将 11 个化学元素符号拖拽到元素周期表（前 18 号元素）的正确位置。"""

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_PERIODIC_TABLE)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 1 关 · 元素请就位")
        self.toast = ToastMessage()
        self.particles = ParticleSystem()
        self.slots: list[TableSlot] = []
        self.tiles: list[DraggableTile] = []
        self.active_tile: DraggableTile | None = None
        self.score = 0
        self.mistakes = 0
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self._pending_scene: str | None = None

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.toast.clear()
        self.particles.clear()
        self.score = 0
        self.mistakes = 0
        self.finished = False
        self.overlay = None
        self._pending_scene = None
        self.active_tile = None

        self.slots = []
        cell_w, cell_h = 84, 84
        gap_x, gap_y = 8, 8
        start_x = (SCREEN_WIDTH - (8 * cell_w + 7 * gap_x)) // 2
        start_y = 294

        missing_specs: list[TableSlot] = []
        for num, symbol, name_zh, row, col, cat, prefilled in _PERIODIC_SPEC:
            rect = pygame.Rect(
                start_x + col * (cell_w + gap_x),
                start_y + row * (cell_h + gap_y),
                cell_w,
                cell_h,
            )
            slot = TableSlot(
                atomic_number=num,
                symbol=symbol,
                name_zh=name_zh,
                category=cat,
                rect=rect,
                prefilled=prefilled,
                filled=prefilled,
            )
            self.slots.append(slot)
            if not prefilled:
                missing_specs.append(slot)

        random.shuffle(missing_specs)
        self.tiles = []
        tile_w, tile_h = 92, 62
        for idx, slot in enumerate(missing_specs):
            row = 0 if idx < 6 else 1
            col = idx if idx < 6 else idx - 6
            cols_in_row = 6 if row == 0 else 5
            row_start_x = (SCREEN_WIDTH - (cols_in_row * tile_w + (cols_in_row - 1) * 14)) // 2
            tx = row_start_x + col * (tile_w + 14)
            ty = 98 + row * (tile_h + 12)
            self.tiles.append(
                DraggableTile(
                    atomic_number=slot.atomic_number,
                    symbol=slot.symbol,
                    name_zh=slot.name_zh,
                    category=slot.category,
                    rect=pygame.Rect(tx, ty, tile_w, tile_h),
                    home_pos=(tx, ty),
                )
            )

    def place_tile_on_slot(self, tile: DraggableTile, slot: TableSlot) -> bool:
        """校验并将元素卡片放入槽位，成功返回 True，错误扣分并回弹。"""
        if slot.filled:
            tile.rect.topleft = tile.home_pos
            return False

        if tile.atomic_number == slot.atomic_number:
            tile.placed = True
            slot.filled = True
            tile.rect.center = slot.rect.center
            self.score += 10
            self.particles.emit_burst(slot.rect.center, COLOR_SUCCESS, count=18)
            self.toast.show(f"就位成功！{slot.atomic_number} 号元素 {slot.name_zh} ({slot.symbol})", COLOR_SUCCESS, 1.6)
            self._check_win()
            return True

        self.mistakes += 1
        self.score = max(0, self.score - 2)
        tile.rect.topleft = tile.home_pos
        self.toast.show(
            f"{tile.symbol}({tile.name_zh}) 不在这里哦，它是 {tile.atomic_number} 号元素",
            COLOR_DANGER,
            2.0,
        )
        return False

    def _check_win(self) -> None:
        if all(slot.filled for slot in self.slots):
            self.finished = True
            stars = 3 if self.mistakes <= 1 else (2 if self.mistakes <= 4 else 1)
            self.state.record_result(SCENE_PERIODIC_TABLE, self.score, stars, True)
            self.overlay = ResultOverlay(
                title="元素周期表补全成功！",
                subtitle=f"错误次数：{self.mistakes} 次，已掌握前 18 号元素排布",
                score_line=f"最终得分：{self.score} 分",
                success=True,
                stars=stars,
                next_scene=SCENE_ELEMENT_CLASSIFY,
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
                    return SCENE_PERIODIC_TABLE
                if action == "next":
                    return SCENE_ELEMENT_CLASSIFY
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for tile in reversed(self.tiles):
                    if not tile.placed and tile.rect.collidepoint(event.pos):
                        tile.dragging = True
                        tile.drag_offset = (event.pos[0] - tile.rect.x, event.pos[1] - tile.rect.y)
                        self.active_tile = tile
                        # Bring to front for rendering
                        self.tiles.remove(tile)
                        self.tiles.append(tile)
                        break

            elif event.type == pygame.MOUSEMOTION and self.active_tile is not None:
                mx, my = event.pos
                ox, oy = self.active_tile.drag_offset
                self.active_tile.rect.topleft = (mx - ox, my - oy)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.active_tile is not None:
                tile = self.active_tile
                tile.dragging = False
                self.active_tile = None
                dropped_slot = next(
                    (s for s in self.slots if not s.filled and s.rect.collidepoint(tile.rect.center)),
                    None,
                )
                if dropped_slot is not None:
                    self.place_tile_on_slot(tile, dropped_slot)
                else:
                    tile.rect.topleft = tile.home_pos
        return self._pending_scene

    def update(self, dt: float) -> str | None:
        self.toast.update(dt)
        self.particles.update(dt)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        # Top tray background
        tray_rect = pygame.Rect(24, 68, SCREEN_WIDTH - 48, 178)
        draw_rounded_card(screen, tray_rect, (255, 255, 255, 210), (147, 197, 253), radius=14)
        tray_hint = self.assets.get_font(14, bold=True).render(
            "拖拽上方元素符号卡片，填入下方前 18 号元素周期表空位",
            True,
            COLOR_TEXT_MUTED,
        )
        screen.blit(tray_hint, (tray_rect.x + 16, tray_rect.y + 8))

        # Periodic table container
        table_bg = pygame.Rect(24, 256, SCREEN_WIDTH - 48, 326)
        draw_rounded_card(screen, table_bg, (255, 255, 255, 224), (148, 163, 184), radius=14)
        header_font = self.assets.get_font(16, bold=True)
        screen.blit(header_font.render("短周期元素周期表 (1 ~ 18 号元素)", True, COLOR_TEXT_DARK), (40, 266))

        # Period labels
        num_font = self.assets.get_font(13, bold=True)
        sym_font = self.assets.get_font(24, bold=True)
        name_font = self.assets.get_font(14)

        drag_center = self.active_tile.rect.center if self.active_tile else None
        for slot in self.slots:
            hovered = bool(drag_center and not slot.filled and slot.rect.collidepoint(drag_center))
            if slot.filled:
                fill = _CATEGORY_COLORS[slot.category]
                border = COLOR_SUCCESS if not slot.prefilled else (100, 116, 139)
                pygame.draw.rect(screen, fill, slot.rect, border_radius=8)
                pygame.draw.rect(screen, border, slot.rect, width=2, border_radius=8)
                screen.blit(num_font.render(str(slot.atomic_number), True, COLOR_TEXT_MUTED), (slot.rect.x + 6, slot.rect.y + 4))
                sym_surf = sym_font.render(slot.symbol, True, COLOR_TEXT_DARK)
                screen.blit(sym_surf, sym_surf.get_rect(center=(slot.rect.centerx, slot.rect.y + 40)))
                nm_surf = name_font.render(slot.name_zh, True, COLOR_TEXT_MUTED)
                screen.blit(nm_surf, nm_surf.get_rect(center=(slot.rect.centerx, slot.rect.bottom - 14)))
            else:
                fill = (219, 234, 254) if hovered else (241, 245, 249)
                border = COLOR_PRIMARY if hovered else (148, 163, 184)
                pygame.draw.rect(screen, fill, slot.rect, border_radius=8)
                pygame.draw.rect(screen, border, slot.rect, width=3 if hovered else 2, border_radius=8)
                screen.blit(num_font.render(str(slot.atomic_number), True, COLOR_PRIMARY), (slot.rect.x + 6, slot.rect.y + 4))
                nm_surf = name_font.render(slot.name_zh, True, COLOR_PRIMARY)
                screen.blit(nm_surf, nm_surf.get_rect(center=(slot.rect.centerx, slot.rect.bottom - 18)))
                q_surf = sym_font.render("?", True, (148, 163, 184))
                screen.blit(q_surf, q_surf.get_rect(center=(slot.rect.centerx, slot.rect.y + 40)))

        # Unplaced draggable tiles
        tile_sym_font = self.assets.get_font(22, bold=True)
        tile_sub_font = self.assets.get_font(12)
        for tile in self.tiles:
            if tile.placed:
                continue
            r = tile.rect
            bg_col = (37, 99, 235) if tile.dragging else (59, 130, 246)
            draw_rounded_card(screen, r, bg_col, (30, 64, 175), radius=10, border_width=2)
            s_surf = tile_sym_font.render(tile.symbol, True, COLOR_TEXT_LIGHT)
            screen.blit(s_surf, s_surf.get_rect(center=(r.centerx, r.y + 23)))
            hint_surf = tile_sub_font.render(tile.name_zh, True, (219, 234, 254))
            screen.blit(hint_surf, hint_surf.get_rect(center=(r.centerx, r.bottom - 13)))

        self.particles.render(screen)
        placed_count = sum(1 for t in self.tiles if t.placed)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"进度: {placed_count}/11",
        )
        self.toast.render(screen, self.assets, y=62)
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

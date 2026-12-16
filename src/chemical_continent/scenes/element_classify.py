"""Level 2 (1P): Element classification drag-and-drop game (元素的秘密)."""

import random
from dataclasses import dataclass

import pygame

from chemical_continent.config import (
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEAL,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    COLOR_WARNING,
    SCENE_BALLOONS_1P,
    SCENE_ELEMENT_CLASSIFY,
    SCENE_LEVEL_SELECT_1P,
    SCENE_MAIN_MENU,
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

# 28 unique elements (fixed duplicate Hg from the 2024 codebase)
_ELEMENTS_CATALOG: tuple[tuple[str, str, str], ...] = (
    ("H", "氢", "非金属元素"),
    ("C", "碳", "非金属元素"),
    ("N", "氮", "非金属元素"),
    ("O", "氧", "非金属元素"),
    ("P", "磷", "非金属元素"),
    ("S", "硫", "非金属元素"),
    ("Cl", "氯", "非金属元素"),
    ("Br", "溴", "非金属元素"),
    ("Si", "硅", "非金属元素"),
    ("He", "氦", "稀有气体元素"),
    ("Ne", "氖", "稀有气体元素"),
    ("Ar", "氩", "稀有气体元素"),
    ("Kr", "氪", "稀有气体元素"),
    ("Li", "锂", "金属元素"),
    ("Be", "铍", "金属元素"),
    ("Na", "钠", "金属元素"),
    ("Mg", "镁", "金属元素"),
    ("Al", "铝", "金属元素"),
    ("K", "钾", "金属元素"),
    ("Ca", "钙", "金属元素"),
    ("Mn", "锰", "金属元素"),
    ("Fe", "铁", "金属元素"),
    ("Cu", "铜", "金属元素"),
    ("Zn", "锌", "金属元素"),
    ("Ag", "银", "金属元素"),
    ("Sn", "锡", "金属元素"),
    ("Pt", "铂", "金属元素"),
    ("Au", "金", "金属元素"),
    ("Hg", "汞", "金属元素"),
    ("Pb", "铅", "金属元素"),
)

_CATEGORY_SPECS: tuple[tuple[str, str, pygame.Rect, tuple[int, int, int]], ...] = (
    ("非金属元素", "如 H、C、O、S、Cl", pygame.Rect(34, 462, 232, 110), COLOR_TEAL),
    ("金属元素", "如 Na、Fe、Cu、Hg（注意汞也是金属）", pygame.Rect(284, 462, 232, 110), COLOR_PRIMARY),
    ("稀有气体元素", "如 He、Ne、Ar、Kr", pygame.Rect(534, 462, 232, 110), COLOR_WARNING),
)


@dataclass
class ElementCard:
    symbol: str
    name_zh: str
    category: str
    rect: pygame.Rect
    home_pos: tuple[int, int]
    classified: bool = False
    dragging: bool = False
    drag_offset: tuple[int, int] = (0, 0)


class ElementClassifyScene(Scene):
    """第 2 关：将 16 个随机元素拖入 非金属 / 金属 / 稀有气体 三个分类框中。"""

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_ELEMENT_CLASSIFY)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 2 关 · 元素的秘密")
        self.toast = ToastMessage()
        self.particles = ParticleSystem()
        self.cards: list[ElementCard] = []
        self.active_card: ElementCard | None = None
        self.category_counts: dict[str, int] = {}
        self.score = 0
        self.mistakes = 0
        self.finished = False
        self.overlay: ResultOverlay | None = None

    def _sample_elements(self) -> list[tuple[str, str, str]]:
        by_cat: dict[str, list[tuple[str, str, str]]] = {
            "非金属元素": [],
            "金属元素": [],
            "稀有气体元素": [],
        }
        for item in _ELEMENTS_CATALOG:
            by_cat[item[2]].append(item)

        picked: list[tuple[str, str, str]] = []
        for items in by_cat.values():
            picked.extend(random.sample(items, min(3, len(items))))

        picked_set = set(picked)
        remaining = [item for item in _ELEMENTS_CATALOG if item not in picked_set]
        picked.extend(random.sample(remaining, 16 - len(picked)))
        random.shuffle(picked)
        return picked

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.toast.clear()
        self.particles.clear()
        self.score = 0
        self.mistakes = 0
        self.finished = False
        self.overlay = None
        self.active_card = None
        self.category_counts = {cat: 0 for cat, _, _, _ in _CATEGORY_SPECS}

        selected = self._sample_elements()
        self.cards = []
        card_w, card_h = 116, 70
        gap_x, gap_y = 28, 16
        start_x = (SCREEN_WIDTH - (4 * card_w + 3 * gap_x)) // 2
        start_y = 92

        for idx, (symbol, name_zh, cat) in enumerate(selected):
            row, col = divmod(idx, 4)
            cx = start_x + col * (card_w + gap_x)
            cy = start_y + row * (card_h + gap_y)
            self.cards.append(
                ElementCard(
                    symbol=symbol,
                    name_zh=name_zh,
                    category=cat,
                    rect=pygame.Rect(cx, cy, card_w, card_h),
                    home_pos=(cx, cy),
                )
            )

    def classify_card(self, card: ElementCard, target_category: str, drop_center: tuple[int, int]) -> bool:
        """判定元素卡片放入分类框的结果，返回 True 表示分类正确。"""
        if card.classified:
            return False
        if card.category == target_category:
            card.classified = True
            self.category_counts[target_category] = self.category_counts.get(target_category, 0) + 1
            self.score += 10
            self.particles.emit_burst(drop_center, COLOR_SUCCESS, count=16)
            self.toast.show(f"正确！{card.symbol}({card.name_zh}) 属于 {target_category}", COLOR_SUCCESS, 1.5)
            self._check_win()
            return True

        self.mistakes += 1
        self.score = max(0, self.score - 2)
        card.rect.topleft = card.home_pos
        self.toast.show(
            f"分类不对哦：{card.symbol}({card.name_zh}) 属于 {card.category}",
            COLOR_DANGER,
            2.1,
        )
        return False

    def _check_win(self) -> None:
        if all(card.classified for card in self.cards):
            self.finished = True
            stars = 3 if self.mistakes <= 1 else (2 if self.mistakes <= 4 else 1)
            self.state.record_result(SCENE_ELEMENT_CLASSIFY, self.score, stars, True)
            self.overlay = ResultOverlay(
                title="元素分类全部完成！",
                subtitle=f"错误次数：{self.mistakes} 次，三类元素辨析清晰！",
                score_line=f"最终得分：{self.score} 分",
                success=True,
                stars=stars,
                next_scene=SCENE_BALLOONS_1P,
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
                    return SCENE_ELEMENT_CLASSIFY
                if action == "next":
                    return SCENE_BALLOONS_1P
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for card in reversed(self.cards):
                    if not card.classified and card.rect.collidepoint(event.pos):
                        card.dragging = True
                        card.drag_offset = (event.pos[0] - card.rect.x, event.pos[1] - card.rect.y)
                        self.active_card = card
                        self.cards.remove(card)
                        self.cards.append(card)
                        break

            elif event.type == pygame.MOUSEMOTION and self.active_card is not None:
                mx, my = event.pos
                ox, oy = self.active_card.drag_offset
                self.active_card.rect.topleft = (mx - ox, my - oy)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.active_card is not None:
                card = self.active_card
                card.dragging = False
                self.active_card = None
                dropped = next(
                    ((cat, rect) for cat, _, rect, _ in _CATEGORY_SPECS if rect.collidepoint(card.rect.center)),
                    None,
                )
                if dropped is not None:
                    self.classify_card(card, dropped[0], dropped[1].center)
                else:
                    card.rect.topleft = card.home_pos
        return None

    def update(self, dt: float) -> str | None:
        self.toast.update(dt)
        self.particles.update(dt)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        board_rect = pygame.Rect(44, 70, SCREEN_WIDTH - 88, 368)
        draw_rounded_card(screen, board_rect, (255, 255, 255, 195), (147, 197, 253), radius=16)

        drag_center = self.active_card.rect.center if self.active_card else None
        cat_title_font = self.assets.get_font(22, bold=True)
        cat_hint_font = self.assets.get_font(13)
        cat_count_font = self.assets.get_font(14, bold=True)

        for cat, desc, rect, accent in _CATEGORY_SPECS:
            hovered = bool(drag_center and rect.collidepoint(drag_center))
            fill = (240, 253, 244, 242) if hovered else (255, 255, 255, 232)
            draw_rounded_card(
                screen,
                rect,
                fill,
                border_color=accent,
                radius=14,
                border_width=4 if hovered else 2,
            )
            title_surf = cat_title_font.render(cat, True, accent)
            screen.blit(title_surf, title_surf.get_rect(center=(rect.centerx, rect.y + 32)))

            desc_surf = cat_hint_font.render(desc, True, COLOR_TEXT_MUTED)
            screen.blit(desc_surf, desc_surf.get_rect(center=(rect.centerx, rect.y + 62)))

            cnt_surf = cat_count_font.render(
                f"已归类: {self.category_counts.get(cat, 0)}",
                True,
                COLOR_TEXT_DARK,
            )
            screen.blit(cnt_surf, cnt_surf.get_rect(center=(rect.centerx, rect.bottom - 18)))

        sym_font = self.assets.get_font(25, bold=True)
        name_font = self.assets.get_font(14)
        for card in self.cards:
            if card.classified:
                continue
            r = card.rect
            fill = (37, 99, 235) if card.dragging else (248, 250, 252)
            border = (29, 78, 216) if card.dragging else (100, 116, 139)
            fg = COLOR_TEXT_LIGHT if card.dragging else COLOR_TEXT_DARK
            sub_fg = (219, 234, 254) if card.dragging else COLOR_TEXT_MUTED
            draw_rounded_card(screen, r, fill, border, radius=12, border_width=2)
            s_surf = sym_font.render(card.symbol, True, fg)
            screen.blit(s_surf, s_surf.get_rect(center=(r.centerx, r.y + 26)))
            n_surf = name_font.render(card.name_zh, True, sub_fg)
            screen.blit(n_surf, n_surf.get_rect(center=(r.centerx, r.bottom - 16)))

        self.particles.render(screen)
        done_count = sum(1 for c in self.cards if c.classified)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"剩余: {16 - done_count}/16",
        )
        self.toast.render(screen, self.assets, y=62)
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

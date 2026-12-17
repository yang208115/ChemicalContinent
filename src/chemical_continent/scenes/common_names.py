"""Level 7 (1P): Common names & chemical formulas matching game (俗名连连看)."""

import random
from dataclasses import dataclass

import pygame

from chemical_continent.config import (
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_PURPLE,
    COLOR_SUCCESS,
    COLOR_TEAL,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_WARNING,
    SCENE_BALANCE_1P,
    SCENE_COMMON_NAMES,
    SCENE_LEVEL_SELECT_1P,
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

_PAIR_COLORS: tuple[tuple[int, int, int], ...] = (
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_PURPLE,
    COLOR_WARNING,
    COLOR_TEAL,
)


@dataclass
class _CardSlot:
    item_id: int
    label: str
    rect: pygame.Rect
    matched_color: tuple[int, int, int] | None = None


class CommonNamesScene(Scene):
    """第 7 关：俗名连连看（3 轮 × 5 组配对，带知识卡与课堂控节奏翻页）。"""

    ROUNDS = 3
    PAIRS_PER_ROUND = 5

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_COMMON_NAMES)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 7 关 · 俗名连连看")
        self.toast = ToastMessage()
        self.particles = ParticleSystem()
        self._items_by_id: dict[int, dict] = {}
        self._round_batches: list[list[int]] = []
        self.round_index = 0
        self.left_cards: list[_CardSlot] = []
        self.right_cards: list[_CardSlot] = []
        self.matched_links: list[tuple[int, int, tuple[int, int, int]]] = []
        self.selected_left: int | None = None
        self.selected_right: int | None = None
        self.round_complete = False
        self.score = 0
        self.mistakes = 0
        self.info_title = "点击左侧俗名与右侧化学式连线配对，下方会实时展示物质性质与用途！"
        self.info_body = "提示：纯碱 (Na2CO3) 虽叫“碱”但属于盐；生石灰 (CaO) 加水放热变成熟石灰 Ca(OH)2。"
        self.info_color = COLOR_PRIMARY
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self.next_round_button = UIButton(
            pygame.Rect(584, 524, 154, 42),
            "下一轮 [SPACE] →",
            bg_color=COLOR_SUCCESS,
            font_size=16,
        )

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.toast.clear()
        self.particles.clear()
        raw_items: list[dict] = list(self.assets.load_json("common_names.json"))
        self._items_by_id = {idx: item for idx, item in enumerate(raw_items)}
        total_needed = min(len(raw_items), self.ROUNDS * self.PAIRS_PER_ROUND)
        picked_ids = random.sample(list(self._items_by_id.keys()), total_needed)
        self._round_batches = [
            picked_ids[i * self.PAIRS_PER_ROUND : (i + 1) * self.PAIRS_PER_ROUND]
            for i in range(self.ROUNDS)
        ]
        self.round_index = 0
        self.score = 0
        self.mistakes = 0
        self.finished = False
        self.overlay = None
        self.info_title = "课堂提示：点击左侧“俗名”与右侧“化学式”完成配对"
        self.info_body = "先点左或先点右均可；每完成一轮可停留讲解全部 5 组物质的用途，再进入下一轮。"
        self.info_color = COLOR_PRIMARY
        self._setup_round()

    def _setup_round(self) -> None:
        batch_ids = self._round_batches[self.round_index]
        right_ids = list(batch_ids)
        random.shuffle(right_ids)
        if right_ids == batch_ids and len(right_ids) > 1:
            right_ids.append(right_ids.pop(0))

        self.left_cards = []
        self.right_cards = []
        self.matched_links = []
        self.selected_left = None
        self.selected_right = None
        self.round_complete = False

        card_w, card_h = 240, 60
        gap_y = 11
        start_y = 96
        for idx, item_id in enumerate(batch_ids):
            y = start_y + idx * (card_h + gap_y)
            self.left_cards.append(
                _CardSlot(
                    item_id=item_id,
                    label=self._items_by_id[item_id]["common"],
                    rect=pygame.Rect(46, y, card_w, card_h),
                )
            )
        for idx, item_id in enumerate(right_ids):
            y = start_y + idx * (card_h + gap_y)
            self.right_cards.append(
                _CardSlot(
                    item_id=item_id,
                    label=self._items_by_id[item_id]["formula"],
                    rect=pygame.Rect(SCREEN_WIDTH - 46 - card_w, y, card_w, card_h),
                )
            )

        self.next_round_button.text = (
            "查看总结 [SPACE] →" if self.round_index + 1 >= self.ROUNDS else "下一轮 [SPACE] →"
        )

    def try_pair(self, left_idx: int, right_idx: int) -> bool:
        """尝试配对左列与右列卡片，返回是否匹配成功。"""
        if self.finished or self.round_complete:
            return False
        if not (0 <= left_idx < len(self.left_cards) and 0 <= right_idx < len(self.right_cards)):
            return False

        left_card = self.left_cards[left_idx]
        right_card = self.right_cards[right_idx]
        if left_card.matched_color is not None or right_card.matched_color is not None:
            return False

        self.selected_left = None
        self.selected_right = None

        if left_card.item_id == right_card.item_id:
            color = _PAIR_COLORS[len(self.matched_links) % len(_PAIR_COLORS)]
            left_card.matched_color = color
            right_card.matched_color = color
            self.matched_links.append((left_idx, right_idx, color))
            self.score += 10
            item = self._items_by_id[left_card.item_id]
            self.info_title = f"配对成功！{item['common']}  =  {item['formula']}（{item['chemical_name']}）"
            self.info_body = item["note"]
            self.info_color = COLOR_SUCCESS
            mid_pos = (
                (left_card.rect.right + right_card.rect.left) // 2,
                (left_card.rect.centery + right_card.rect.centery) // 2,
            )
            self.particles.emit_burst(mid_pos, color, count=16)
            self.toast.show(f"{item['common']} ↔ {item['formula']} 配对正确！+10", COLOR_SUCCESS, 1.3)

            if len(self.matched_links) == len(self.left_cards):
                self.round_complete = True
            return True

        self.mistakes += 1
        self.score = max(0, self.score - 2)
        left_item = self._items_by_id[left_card.item_id]
        right_item = self._items_by_id[right_card.item_id]
        self.info_title = f"还没配对成功哦：{left_item['common']} ≠ {right_item['formula']}"
        self.info_body = f"提示：{right_item['formula']} 是「{right_item['chemical_name']}」，请再看看左侧俗名里哪一项对应它。"
        self.info_color = COLOR_DANGER
        self.toast.show("这两项不对应，再仔细想想哦！", COLOR_DANGER, 1.6)
        return False

    def advance_round(self) -> None:
        if not self.round_complete or self.finished:
            return
        if self.round_index + 1 < self.ROUNDS:
            self.round_index += 1
            self._setup_round()
        else:
            self._finish()

    def _finish(self) -> None:
        self.finished = True
        stars = 3 if self.mistakes <= 1 else (2 if self.mistakes <= 4 else 1)
        self.state.record_result(SCENE_COMMON_NAMES, self.score, stars, True)
        self.overlay = ResultOverlay(
            title="俗名连连看全部完成！",
            subtitle=f"已掌握 {self.ROUNDS * self.PAIRS_PER_ROUND} 组高频化学俗名与化学式，失误 {self.mistakes} 次",
            score_line=f"最终得分：{self.score} 分",
            success=True,
            stars=stars,
            next_scene=SCENE_BALANCE_1P,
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
                    return SCENE_COMMON_NAMES
                if action == "next":
                    return SCENE_BALANCE_1P
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if self.round_complete:
                if self.next_round_button.handle_event(event):
                    self.advance_round()
                    continue
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.advance_round()
                    continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not self.round_complete:
                for idx, card in enumerate(self.left_cards):
                    if card.matched_color is None and card.rect.collidepoint(event.pos):
                        if self.selected_right is not None:
                            self.try_pair(idx, self.selected_right)
                        else:
                            self.selected_left = None if self.selected_left == idx else idx
                        break
                else:
                    for idx, card in enumerate(self.right_cards):
                        if card.matched_color is None and card.rect.collidepoint(event.pos):
                            if self.selected_left is not None:
                                self.try_pair(self.selected_left, idx)
                            else:
                                self.selected_right = None if self.selected_right == idx else idx
                            break
        return None

    def update(self, dt: float) -> str | None:
        self.toast.update(dt)
        self.particles.update(dt)
        return None

    def _render_fitted_formula(self, formula: str, max_w: int, color: tuple[int, int, int]) -> pygame.Surface:
        size = 24
        surf = render_formula(self.assets, formula, size, color, bold=True)
        while surf.get_width() > max_w and size > 14:
            size -= 2
            surf = render_formula(self.assets, formula, size, color, bold=True)
        return surf

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        # Center connection channel backdrop
        channel_rect = pygame.Rect(298, 94, 204, 354)
        draw_rounded_card(screen, channel_rect, (255, 255, 255, 130), (147, 197, 253), radius=14, shadow=False)

        # Matched lines
        for l_idx, r_idx, color in self.matched_links:
            p1 = (self.left_cards[l_idx].rect.right + 2, self.left_cards[l_idx].rect.centery)
            p2 = (self.right_cards[r_idx].rect.left - 2, self.right_cards[r_idx].rect.centery)
            pygame.draw.line(screen, color, p1, p2, 4)
            pygame.draw.circle(screen, color, p1, 6)
            pygame.draw.circle(screen, color, p2, 6)

        # Active preview line from selected card to cursor
        mouse_pos = pygame.mouse.get_pos()
        if self.selected_left is not None and not self.round_complete:
            anchor = (self.left_cards[self.selected_left].rect.right + 2, self.left_cards[self.selected_left].rect.centery)
            pygame.draw.line(screen, COLOR_PRIMARY, anchor, mouse_pos, 3)
            pygame.draw.circle(screen, COLOR_PRIMARY, anchor, 5)
        elif self.selected_right is not None and not self.round_complete:
            anchor = (self.right_cards[self.selected_right].rect.left - 2, self.right_cards[self.selected_right].rect.centery)
            pygame.draw.line(screen, COLOR_PRIMARY, anchor, mouse_pos, 3)
            pygame.draw.circle(screen, COLOR_PRIMARY, anchor, 5)

        left_font = self.assets.get_font(20, bold=True)
        for idx, card in enumerate(self.left_cards):
            selected = self.selected_left == idx
            hovered = card.matched_color is None and card.rect.collidepoint(mouse_pos)
            if card.matched_color is not None:
                fill, border, fg = (240, 253, 244, 242), card.matched_color, card.matched_color
            elif selected:
                fill, border, fg = COLOR_PRIMARY, (30, 58, 138), COLOR_TEXT_LIGHT
            else:
                fill = (239, 246, 255, 245) if hovered else (255, 255, 255, 242)
                border = COLOR_PRIMARY if hovered else (148, 163, 184)
                fg = COLOR_TEXT_DARK
            draw_rounded_card(screen, card.rect, fill, border, radius=12, border_width=3 if selected else 2)
            lbl = left_font.render(card.label, True, fg)
            screen.blit(lbl, lbl.get_rect(center=card.rect.center))

        for idx, card in enumerate(self.right_cards):
            selected = self.selected_right == idx
            hovered = card.matched_color is None and card.rect.collidepoint(mouse_pos)
            if card.matched_color is not None:
                fill, border, fg = (240, 253, 244, 242), card.matched_color, card.matched_color
            elif selected:
                fill, border, fg = COLOR_PRIMARY, (30, 58, 138), COLOR_TEXT_LIGHT
            else:
                fill = (239, 246, 255, 245) if hovered else (255, 255, 255, 242)
                border = COLOR_PRIMARY if hovered else (148, 163, 184)
                fg = COLOR_TEXT_DARK
            draw_rounded_card(screen, card.rect, fill, border, radius=12, border_width=3 if selected else 2)
            f_surf = self._render_fitted_formula(card.label, card.rect.width - 24, fg)
            screen.blit(f_surf, f_surf.get_rect(center=card.rect.center))

        # Bottom knowledge explanation card
        info_rect = pygame.Rect(46, 464, SCREEN_WIDTH - 92, 116)
        draw_rounded_card(screen, info_rect, (255, 255, 255, 242), self.info_color, radius=14, border_width=2)
        t_font = self.assets.get_font(18, bold=True)
        b_font = self.assets.get_font(15)
        screen.blit(t_font.render(self.info_title, True, self.info_color), (info_rect.x + 18, info_rect.y + 12))

        max_body_w = (self.next_round_button.rect.left - info_rect.x - 30) if self.round_complete else (info_rect.width - 36)
        body_lines = wrap_text(b_font, self.info_body, max_body_w)
        by = info_rect.y + 44
        for line in body_lines[:3]:
            screen.blit(b_font.render(line, True, COLOR_TEXT_DARK), (info_rect.x + 18, by))
            by += 22

        if self.round_complete:
            self.next_round_button.render(screen, self.assets, mouse_pos)

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"第 {self.round_index + 1}/{self.ROUNDS} 轮 · {len(self.matched_links)}/{len(self.left_cards)}",
        )
        self.toast.render(screen, self.assets, y=59)
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

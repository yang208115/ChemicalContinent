"""Level selection scenes for 1-player (6 levels) and 2-player (2 levels)."""

import pygame

from chemical_continent.config import (
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SINGLE_PLAYER_LEVELS,
    TWO_PLAYER_LEVELS,
    LevelMeta,
)
from chemical_continent.core import AssetManager, GameState, wrap_text
from chemical_continent.engine import Scene
from chemical_continent.ui import TopBar, draw_rounded_card


class LevelSelectScene(Scene):
    """关卡选择场景（支持单人 6 关与双人 2 关卡片视图）。"""

    def __init__(self, assets: AssetManager, state: GameState, mode: int) -> None:
        scene_name = SCENE_LEVEL_SELECT_1P if mode == 1 else SCENE_LEVEL_SELECT_2P
        super().__init__(scene_name)
        self.assets = assets
        self.state = state
        self.mode = mode
        self.levels: tuple[LevelMeta, ...] = SINGLE_PLAYER_LEVELS if mode == 1 else TWO_PLAYER_LEVELS
        self.top_bar = TopBar(
            "单人闯关 · 选择关卡" if mode == 1 else "双人对战 · 选择模式",
            back_text="← 主菜单",
        )
        self.card_rects: list[pygame.Rect] = self._compute_card_rects()

    def _compute_card_rects(self) -> list[pygame.Rect]:
        if self.mode == 1:
            rects: list[pygame.Rect] = []
            card_w, card_h = 230, 198
            gap_x, gap_y = 24, 24
            start_x = (SCREEN_WIDTH - (3 * card_w + 2 * gap_x)) // 2
            start_y = 92
            for idx in range(len(self.levels)):
                row, col = divmod(idx, 3)
                rects.append(
                    pygame.Rect(
                        start_x + col * (card_w + gap_x),
                        start_y + row * (card_h + gap_y),
                        card_w,
                        card_h,
                    )
                )
            return rects

        card_w, card_h = 330, 270
        gap_x = 40
        start_x = (SCREEN_WIDTH - (2 * card_w + gap_x)) // 2
        start_y = 148
        return [
            pygame.Rect(start_x + idx * (card_w + gap_x), start_y, card_w, card_h)
            for idx in range(len(self.levels))
        ]

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_MAIN_MENU
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return SCENE_MAIN_MENU
                num_key = event.key - pygame.K_1
                if 0 <= num_key < len(self.levels):
                    return self.levels[num_key].scene_name
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, lvl in zip(self.card_rects, self.levels):
                    if rect.collidepoint(event.pos):
                        return lvl.scene_name
        return None

    def update(self, dt: float) -> str | None:
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        mouse_pos = pygame.mouse.get_pos()
        star_img = self.assets.get_image("star.png", size=(20, 20))
        badge_font = self.assets.get_font(14, bold=True)
        title_font = self.assets.get_font(21, bold=True)
        sub_font = self.assets.get_font(15)
        score_font = self.assets.get_font(14, bold=True)

        for rect, lvl in zip(self.card_rects, self.levels):
            hovered = rect.collidepoint(mouse_pos)
            draw_rect = rect.move(0, -4) if hovered else rect
            border_color = lvl.accent_color if hovered else (203, 213, 225)
            draw_rounded_card(
                screen,
                draw_rect,
                (255, 255, 255, 242),
                border_color=border_color,
                radius=16,
                border_width=3 if hovered else 2,
            )

            # Top accent ribbon
            ribbon = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, 38)
            pygame.draw.rect(
                screen,
                lvl.accent_color,
                ribbon,
                border_top_left_radius=14,
                border_top_right_radius=14,
            )
            badge_surf = badge_font.render(f"第 {lvl.number} 关  [按 {lvl.number}]", True, COLOR_TEXT_LIGHT)
            screen.blit(badge_surf, (ribbon.x + 14, ribbon.y + 9))

            cleared = lvl.scene_name in self.state.completed_levels
            if cleared:
                ok_surf = badge_font.render("已通关", True, (220, 252, 231))
                screen.blit(ok_surf, (ribbon.right - ok_surf.get_width() - 12, ribbon.y + 9))

            # Title & wrapped subtitle
            title_surf = title_font.render(lvl.title, True, COLOR_TEXT_DARK)
            screen.blit(title_surf, (draw_rect.x + 16, draw_rect.y + 52))

            lines = wrap_text(sub_font, lvl.subtitle, draw_rect.width - 32)
            ly = draw_rect.y + 86
            for line in lines[:3]:
                screen.blit(sub_font.render(line, True, COLOR_TEXT_MUTED), (draw_rect.x + 16, ly))
                ly += 22

            # Footer: stars & best score
            footer_y = draw_rect.bottom - 38
            pygame.draw.line(
                screen,
                (226, 232, 240),
                (draw_rect.x + 14, footer_y - 8),
                (draw_rect.right - 14, footer_y - 8),
                1,
            )

            earned_stars = self.state.level_stars.get(lvl.scene_name, 0)
            best_score = self.state.best_scores.get(lvl.scene_name, 0)
            if self.mode == 1:
                for s_idx in range(3):
                    s_pos = (draw_rect.x + 16 + s_idx * 24, footer_y)
                    if s_idx < earned_stars:
                        screen.blit(star_img, s_pos)
                    else:
                        faded = star_img.copy()
                        faded.set_alpha(48)
                        screen.blit(faded, s_pos)
                score_txt = f"最高分: {best_score}" if best_score > 0 else "点击开始"
                score_col = COLOR_SUCCESS if cleared else COLOR_PRIMARY
            else:
                score_txt = f"历史最高分: {best_score}" if best_score > 0 else "双人同屏竞技"
                score_col = COLOR_PRIMARY

            score_surf = score_font.render(score_txt, True, score_col)
            screen.blit(
                score_surf,
                (draw_rect.right - score_surf.get_width() - 16, footer_y + 2),
            )

        level_ids = [lvl.scene_name for lvl in self.levels]
        cleared_count = len(self.state.completed_levels.intersection(level_ids))
        extra = f"已通关 {cleared_count}/{len(self.levels)}"
        self.top_bar.render(screen, self.assets, extra_text=extra)

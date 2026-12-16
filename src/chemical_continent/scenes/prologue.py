"""Prologue scene with dt-driven typewriter effect."""

import pygame

from chemical_continent.config import (
    COLOR_PRIMARY,
    COLOR_TEXT_DARK,
    COLOR_TEXT_MUTED,
    SCENE_MAIN_MENU,
    SCENE_PROLOGUE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, wrap_text
from chemical_continent.engine import Scene
from chemical_continent.ui import UIButton, draw_rounded_card

_STORY_TEXT = (
    "在“化学大陆”，金属元素与其他元素之间的矛盾愈演愈烈，演变成了一场激烈的元素之战。\n"
    "主角在做化学实验时意外睡着，醒来却发现自己身处陌生战场。\n"
    "危急时刻，金属小兵向他发起袭击，一位身着“碳 (C)”战袍的战士挺身而出救下了他。\n"
    "为了报答救命之恩，主角决定运用化学知识，帮助非金属与稀有气体元素平息这场元素争端……"
)


class PrologueScene(Scene):
    """开场剧情场景，使用 dt 控制打字机动画，支持随时点击或按键跳过。"""

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_PROLOGUE)
        self.assets = assets
        self.state = state
        self.chars_per_sec = 26.0
        self.visible_chars = 0.0
        self.done_typing = False
        self.wait_after_done = 0.0
        self._lines: list[str] = []
        self.skip_button = UIButton(
            pygame.Rect(SCREEN_WIDTH - 154, SCREEN_HEIGHT - 68, 126, 40),
            "跳过序章 →",
            bg_color=COLOR_PRIMARY,
            font_size=16,
        )

    def on_enter(self, screen: pygame.Surface) -> None:
        self.visible_chars = 0.0
        self.done_typing = False
        self.wait_after_done = 0.0
        font = self.assets.get_font(22)
        self._lines = wrap_text(font, _STORY_TEXT, 610)
        self.state.prologue_seen = True

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.skip_button.handle_event(event):
                return SCENE_MAIN_MENU
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return SCENE_MAIN_MENU
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    if not self.done_typing:
                        self.visible_chars = float(sum(len(line) for line in self._lines))
                        self.done_typing = True
                    else:
                        return SCENE_MAIN_MENU
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not self.done_typing:
                    self.visible_chars = float(sum(len(line) for line in self._lines))
                    self.done_typing = True
                else:
                    return SCENE_MAIN_MENU
        return None

    def update(self, dt: float) -> str | None:
        total_chars = sum(len(line) for line in self._lines)
        if not self.done_typing:
            self.visible_chars += self.chars_per_sec * dt
            if self.visible_chars >= total_chars:
                self.visible_chars = float(total_chars)
                self.done_typing = True
        else:
            self.wait_after_done += dt
            if self.wait_after_done >= 2.5:
                return SCENE_MAIN_MENU
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        card_rect = pygame.Rect(70, 95, SCREEN_WIDTH - 140, 390)
        draw_rounded_card(screen, card_rect, (255, 255, 255, 236), (147, 197, 253), radius=18)

        title_font = self.assets.get_font(26, bold=True)
        heading = title_font.render("序章 · 初临化学大陆", True, COLOR_PRIMARY)
        screen.blit(heading, (card_rect.x + 34, card_rect.y + 28))

        pygame.draw.line(
            screen,
            (203, 213, 225),
            (card_rect.x + 34, card_rect.y + 68),
            (card_rect.right - 34, card_rect.y + 68),
            2,
        )

        body_font = self.assets.get_font(22)
        remaining = int(self.visible_chars)
        y = card_rect.y + 92
        for line in self._lines:
            if remaining <= 0:
                break
            shown = line[:remaining]
            remaining -= len(line)
            surf = body_font.render(shown, True, COLOR_TEXT_DARK)
            screen.blit(surf, (card_rect.x + 36, y))
            y += 42

        hint_font = self.assets.get_font(15)
        hint_text = "点击屏幕或按 SPACE 继续" if self.done_typing else "点击屏幕或按 SPACE 立即显示全文"
        hint_surf = hint_font.render(hint_text, True, COLOR_TEXT_MUTED)
        screen.blit(hint_surf, (card_rect.x + 36, card_rect.bottom - 38))

        self.skip_button.render(screen, self.assets)

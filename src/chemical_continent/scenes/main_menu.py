"""Main menu scene with floating title, chemical formula background, and mode routing."""

import math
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
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCENE_PROLOGUE,
    SCENE_QUIT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SINGLE_PLAYER_LEVELS,
    TWO_PLAYER_LEVELS,
)
from chemical_continent.core import AssetManager, GameState, render_formula
from chemical_continent.engine import Scene
from chemical_continent.ui import UIButton, draw_rounded_card


@dataclass
class _FloatingSymbol:
    text: str
    x: float
    y: float
    speed_y: float
    phase: float


class MainMenuScene(Scene):
    """主菜单场景，负责单人/双人模式入口、序章回看、音乐控制与会话进度展示。"""

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_MAIN_MENU)
        self.assets = assets
        self.state = state
        self.elapsed = 0.0
        self.symbols: list[_FloatingSymbol] = []
        self._symbol_surfaces: dict[str, pygame.Surface] = {}

        self.btn_1p = UIButton(
            pygame.Rect(150, 320, 236, 62),
            f"单人闯关 ({len(SINGLE_PLAYER_LEVELS)} 关)",
            bg_color=COLOR_PRIMARY,
            font_size=22,
        )
        self.btn_2p = UIButton(
            pygame.Rect(414, 320, 236, 62),
            f"双人对战 ({len(TWO_PLAYER_LEVELS)} 关)",
            bg_color=COLOR_TEAL,
            font_size=22,
        )
        self.btn_prologue = UIButton(
            pygame.Rect(150, 404, 236, 48),
            "重温序章剧情",
            bg_color=(71, 85, 105),
            font_size=18,
        )
        self.btn_quit = UIButton(
            pygame.Rect(414, 404, 236, 48),
            "退出游戏",
            bg_color=COLOR_DANGER,
            font_size=18,
        )
        self.btn_mute = UIButton(
            pygame.Rect(SCREEN_WIDTH - 116, 16, 98, 36),
            "音乐: 开",
            bg_color=(30, 41, 59),
            font_size=15,
        )

    def on_enter(self, screen: pygame.Surface) -> None:
        self.elapsed = 0.0
        self.assets.play_bgm()
        choices = ["H2O", "CO2", "O2", "NaCl", "H2SO4", "CH4", "NH3", "Fe2O3"]
        self._symbol_surfaces = {
            s: render_formula(self.assets, s, 26, (255, 255, 255), bold=True) for s in choices
        }
        for surf in self._symbol_surfaces.values():
            surf.set_alpha(95)

        self.symbols = [
            _FloatingSymbol(
                text=choices[i % len(choices)],
                x=60.0 + i * 92.0,
                y=float(random.randint(60, SCREEN_HEIGHT - 60)),
                speed_y=random.uniform(14.0, 26.0),
                phase=random.uniform(0.0, math.tau),
            )
            for i in range(8)
        ]

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.btn_1p.handle_event(event):
                return SCENE_LEVEL_SELECT_1P
            if self.btn_2p.handle_event(event):
                return SCENE_LEVEL_SELECT_2P
            if self.btn_prologue.handle_event(event):
                return SCENE_PROLOGUE
            if self.btn_quit.handle_event(event):
                return SCENE_QUIT
            if self.btn_mute.handle_event(event):
                self.assets.toggle_mute()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    return SCENE_LEVEL_SELECT_1P
                if event.key == pygame.K_2:
                    return SCENE_LEVEL_SELECT_2P
                if event.key == pygame.K_m:
                    self.assets.toggle_mute()
                if event.key == pygame.K_ESCAPE:
                    return SCENE_QUIT
        return None

    def update(self, dt: float) -> str | None:
        self.elapsed += dt
        for sym in self.symbols:
            sym.y -= sym.speed_y * dt
            if sym.y < -40:
                sym.y = float(SCREEN_HEIGHT + 30)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        for sym in self.symbols:
            surf = self._symbol_surfaces.get(sym.text)
            if surf is not None:
                dx = math.sin(self.elapsed * 1.5 + sym.phase) * 10.0
                screen.blit(surf, (int(sym.x + dx), int(sym.y)))

        title_img = self.assets.get_image("title.png", size=(640, 132), alpha=True)
        bob_y = int(math.sin(self.elapsed * 2.2) * 5.0)
        screen.blit(title_img, (80, 68 + bob_y))

        sub_pill = pygame.Rect(210, 218, 380, 34)
        draw_rounded_card(screen, sub_pill, (15, 23, 42, 190), (147, 197, 253), radius=17, shadow=False)
        sub_font = self.assets.get_font(16, bold=True)
        sub_surf = sub_font.render("在趣味关卡中掌握元素周期、化合价与反应规律", True, COLOR_TEXT_LIGHT)
        screen.blit(sub_surf, sub_surf.get_rect(center=sub_pill.center))

        # Session progress pill
        level_ids = [meta.scene_name for meta in SINGLE_PLAYER_LEVELS]
        cleared = len(self.state.completed_levels.intersection(level_ids))
        stars = self.state.total_stars(level_ids)
        prog_rect = pygame.Rect(220, 476, 360, 40)
        draw_rounded_card(screen, prog_rect, (255, 255, 255, 228), (148, 163, 184), radius=20)
        prog_font = self.assets.get_font(16, bold=True)
        prog_text = f"单人已通关 {cleared}/{len(level_ids)} 关   ·   总星数 ★ {stars}/{len(level_ids) * 3}"
        prog_surf = prog_font.render(
            prog_text,
            True,
            COLOR_SUCCESS if cleared == len(level_ids) else COLOR_TEXT_DARK,
        )
        screen.blit(prog_surf, prog_surf.get_rect(center=prog_rect.center))

        footer_pill = pygame.Rect(145, 540, 510, 32)
        draw_rounded_card(screen, footer_pill, (15, 23, 42, 185), (148, 163, 184), radius=16, border_width=1, shadow=False)
        footer_font = self.assets.get_font(14)
        footer_surf = footer_font.render(
            "快捷键: [1] 单人闯关  [2] 双人对战  [M] 音乐开关  [ESC] 退出",
            True,
            COLOR_TEXT_LIGHT,
        )
        screen.blit(footer_surf, footer_surf.get_rect(center=footer_pill.center))

        mouse_pos = pygame.mouse.get_pos()
        self.btn_mute.text = "音乐: 关" if self.assets.is_muted else "音乐: 开"
        self.btn_1p.render(screen, self.assets, mouse_pos)
        self.btn_2p.render(screen, self.assets, mouse_pos)
        self.btn_prologue.render(screen, self.assets, mouse_pos)
        self.btn_quit.render(screen, self.assets, mouse_pos)
        self.btn_mute.render(screen, self.assets, mouse_pos)

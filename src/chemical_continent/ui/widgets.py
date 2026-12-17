"""Reusable UI components: buttons, HUD top bar, toast banners, and result overlays."""

import pygame

from chemical_continent.config import (
    COLOR_AMBER,
    COLOR_CARD_SOLID,
    COLOR_DANGER,
    COLOR_HUD_BG,
    COLOR_PRIMARY,
    COLOR_PRIMARY_HOVER,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    COLOR_WARNING,
    SCREEN_WIDTH,
)
from chemical_continent.core.assets import AssetManager
from chemical_continent.core.chemistry import wrap_text


def draw_rounded_card(
    screen: pygame.Surface,
    rect: pygame.Rect,
    bg_color: tuple[int, ...] = (255, 255, 255, 238),
    border_color: tuple[int, int, int] = (203, 213, 225),
    radius: int = 14,
    border_width: int = 2,
    shadow: bool = True,
) -> None:
    """绘制带可选柔和投影与半透明填充的圆角卡片。"""
    if shadow:
        shadow_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surf,
            (15, 23, 42, 42),
            shadow_surf.get_rect(),
            border_radius=radius,
        )
        screen.blit(shadow_surf, (rect.x + 2, rect.y + 4))

    if len(bg_color) == 4:
        card_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(card_surf, bg_color, card_surf.get_rect(), border_radius=radius)
        screen.blit(card_surf, rect.topleft)
    else:
        pygame.draw.rect(screen, bg_color, rect, border_radius=radius)

    if border_width > 0:
        pygame.draw.rect(screen, border_color, rect, width=border_width, border_radius=radius)


class UIButton:
    """带悬停高亮与可选快捷键徽章的现代圆角按钮。"""

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        bg_color: tuple[int, int, int] = COLOR_PRIMARY,
        hover_color: tuple[int, int, int] | None = None,
        text_color: tuple[int, int, int] = COLOR_TEXT_LIGHT,
        font_size: int = 20,
        radius: int = 10,
        badge: str | None = None,
    ) -> None:
        self.rect = rect
        self.text = text
        self.bg_color = bg_color
        self.hover_color = hover_color or tuple(min(255, c + 24) for c in bg_color)
        self.text_color = text_color
        self.font_size = font_size
        self.radius = radius
        self.badge = badge
        self.enabled = True

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self.enabled:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(event.pos)
        return False

    def render(
        self,
        screen: pygame.Surface,
        assets: AssetManager,
        mouse_pos: tuple[int, int] | None = None,
    ) -> None:
        pos = mouse_pos or pygame.mouse.get_pos()
        hovered = self.enabled and self.rect.collidepoint(pos)
        fill = (148, 163, 184) if not self.enabled else (self.hover_color if hovered else self.bg_color)
        draw_rect = self.rect.move(0, -1) if hovered else self.rect

        shadow_rect = draw_rect.move(0, 3)
        shadow_surf = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surf, (15, 23, 42, 48), shadow_surf.get_rect(), border_radius=self.radius)
        screen.blit(shadow_surf, shadow_rect.topleft)

        pygame.draw.rect(screen, fill, draw_rect, border_radius=self.radius)
        border_col = tuple(max(0, c - 26) for c in fill)
        pygame.draw.rect(screen, border_col, draw_rect, width=1, border_radius=self.radius)

        font = assets.get_font(self.font_size, bold=True)
        label = font.render(self.text, True, self.text_color)
        label_rect = label.get_rect(center=draw_rect.center)
        screen.blit(label, label_rect)

        if self.badge:
            badge_font = assets.get_font(12, bold=True)
            badge_surf = badge_font.render(self.badge, True, fill)
            badge_box = pygame.Rect(
                draw_rect.right - badge_surf.get_width() - 16,
                draw_rect.y + 6,
                badge_surf.get_width() + 10,
                badge_surf.get_height() + 4,
            )
            pygame.draw.rect(screen, (255, 255, 255), badge_box, border_radius=6)
            screen.blit(badge_surf, (badge_box.x + 5, badge_box.y + 2))


class TopBar:
    """统一关卡顶部导航与状态栏（返回按钮、关卡标题、分数/信息胶囊、静音切换）。"""

    def __init__(self, title: str, back_text: str = "← 选关") -> None:
        self.title = title
        self.back_button = UIButton(
            pygame.Rect(14, 10, 96, 36),
            back_text,
            bg_color=(51, 65, 85),
            hover_color=(71, 85, 105),
            font_size=16,
            radius=8,
        )
        self.mute_button = UIButton(
            pygame.Rect(SCREEN_WIDTH - 96, 10, 82, 36),
            "音乐",
            bg_color=(51, 65, 85),
            hover_color=(71, 85, 105),
            font_size=15,
            radius=8,
        )

    def handle_event(self, event: pygame.event.Event, assets: AssetManager) -> str | None:
        """返回 'back' 表示退出到上一级；静音按键会在内部直接处理。"""
        if self.back_button.handle_event(event):
            return "back"
        if self.mute_button.handle_event(event):
            assets.toggle_mute()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            assets.toggle_mute()
        return None

    def render(
        self,
        screen: pygame.Surface,
        assets: AssetManager,
        score_text: str = "",
        extra_text: str = "",
    ) -> None:
        bar_surf = pygame.Surface((SCREEN_WIDTH, 56), pygame.SRCALPHA)
        bar_surf.fill(COLOR_HUD_BG)
        screen.blit(bar_surf, (0, 0))
        pygame.draw.line(screen, (148, 163, 184), (0, 56), (SCREEN_WIDTH, 56), 1)

        mouse_pos = pygame.mouse.get_pos()
        self.back_button.render(screen, assets, mouse_pos)
        self.mute_button.text = "静音" if assets.is_muted else "音乐"
        self.mute_button.bg_color = (100, 116, 139) if assets.is_muted else COLOR_PRIMARY
        self.mute_button.hover_color = (148, 163, 184) if assets.is_muted else COLOR_PRIMARY_HOVER
        self.mute_button.render(screen, assets, mouse_pos)

        title_font = assets.get_font(22, bold=True)
        title_surf = title_font.render(self.title, True, COLOR_TEXT_LIGHT)
        screen.blit(title_surf, (124, 15))

        info_font = assets.get_font(17, bold=True)
        right_edge = self.mute_button.rect.left - 12
        for text, pill_bg in ((extra_text, (30, 58, 138)), (score_text, (20, 83, 45))):
            if not text:
                continue
            surf = info_font.render(text, True, COLOR_TEXT_LIGHT)
            pill_w = surf.get_width() + 20
            pill_rect = pygame.Rect(right_edge - pill_w, 12, pill_w, 32)
            pygame.draw.rect(screen, pill_bg, pill_rect, border_radius=16)
            pygame.draw.rect(screen, (148, 163, 184), pill_rect, width=1, border_radius=16)
            screen.blit(surf, surf.get_rect(center=pill_rect.center))
            right_edge = pill_rect.left - 10


class ToastMessage:
    """非阻塞底部/顶部提示横幅，通过 dt 自动淡出。"""

    def __init__(self) -> None:
        self.text = ""
        self.color: tuple[int, int, int] = COLOR_PRIMARY
        self.timer = 0.0

    def show(self, text: str, color: tuple[int, int, int] = COLOR_PRIMARY, duration: float = 2.0) -> None:
        self.text = text
        self.color = color
        self.timer = duration

    def clear(self) -> None:
        self.text = ""
        self.timer = 0.0

    def update(self, dt: float) -> None:
        if self.timer > 0.0:
            self.timer = max(0.0, self.timer - dt)
            if self.timer == 0.0:
                self.text = ""

    def render(self, screen: pygame.Surface, assets: AssetManager, y: int = 64) -> None:
        if not self.text or self.timer <= 0.0:
            return
        font = assets.get_font(16, bold=True)
        surf = font.render(self.text, True, COLOR_TEXT_LIGHT)
        box_w = min(SCREEN_WIDTH - 40, surf.get_width() + 36)
        box_rect = pygame.Rect((SCREEN_WIDTH - box_w) // 2, y, box_w, 34)
        panel = pygame.Surface((box_rect.width, box_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (*self.color, 232), panel.get_rect(), border_radius=17)
        screen.blit(panel, box_rect.topleft)
        screen.blit(surf, surf.get_rect(center=box_rect.center))


class ResultOverlay:
    """通关/结算统一弹窗，支持星级展示与动态按钮路由。"""

    def __init__(
        self,
        title: str,
        subtitle: str,
        score_line: str,
        success: bool = True,
        stars: int = 0,
        next_scene: str | None = None,
        back_scene: str = "",
        menu_scene: str = "",
    ) -> None:
        self.title = title
        self.subtitle = subtitle
        self.score_line = score_line
        self.success = success
        self.stars = max(0, min(3, stars))
        self.next_scene = next_scene
        self.back_scene = back_scene
        self.menu_scene = menu_scene

        self.card_rect = pygame.Rect(140, 110, 520, 380)
        actions: list[tuple[str, str, tuple[int, int, int]]] = [
            ("retry", "重玩本关", COLOR_WARNING),
        ]
        if next_scene:
            actions.append(("next", "下一关", COLOR_SUCCESS))
        actions.append(("back", "返回选关", COLOR_PRIMARY))
        actions.append(("menu", "主菜单", (71, 85, 105)))

        btn_w = 108 if len(actions) == 4 else 130
        gap = 12
        total_w = len(actions) * btn_w + (len(actions) - 1) * gap
        start_x = self.card_rect.centerx - total_w // 2
        btn_y = self.card_rect.bottom - 70

        self.buttons: list[tuple[str, UIButton]] = []
        for idx, (action, label, color) in enumerate(actions):
            bx = start_x + idx * (btn_w + gap)
            self.buttons.append(
                (action, UIButton(pygame.Rect(bx, btn_y, btn_w, 44), label, bg_color=color, font_size=17))
            )

    def handle_event(self, event: pygame.event.Event) -> str | None:
        for action, button in self.buttons:
            if button.handle_event(event):
                return action
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                return "retry"
            if event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.next_scene:
                return "next"
            if event.key == pygame.K_ESCAPE:
                return "back"
        return None

    def render(self, screen: pygame.Surface, assets: AssetManager) -> None:
        dim = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        dim.fill((15, 23, 42, 145))
        screen.blit(dim, (0, 0))

        accent = COLOR_SUCCESS if self.success else COLOR_DANGER
        draw_rounded_card(screen, self.card_rect, COLOR_CARD_SOLID, border_color=accent, radius=18, border_width=3)

        header_rect = pygame.Rect(self.card_rect.x, self.card_rect.y, self.card_rect.width, 64)
        pygame.draw.rect(
            screen,
            accent,
            header_rect,
            border_top_left_radius=16,
            border_top_right_radius=16,
        )

        title_font = assets.get_font(28, bold=True)
        title_surf = title_font.render(self.title, True, COLOR_TEXT_LIGHT)
        screen.blit(title_surf, title_surf.get_rect(center=header_rect.center))

        y_cursor = header_rect.bottom + 24
        if self.stars > 0:
            star_img = assets.get_image("star.png", size=(42, 42))
            total_stars_w = 3 * 42 + 2 * 16
            sx = self.card_rect.centerx - total_stars_w // 2
            for idx in range(3):
                pos = (sx + idx * 58, y_cursor)
                if idx < self.stars:
                    screen.blit(star_img, pos)
                else:
                    dim_star = star_img.copy()
                    dim_star.set_alpha(55)
                    screen.blit(dim_star, pos)
            y_cursor += 58
        elif self.success:
            win_img = assets.get_image("win.png", size=(76, 76))
            screen.blit(win_img, win_img.get_rect(center=(self.card_rect.centerx, y_cursor + 32)))
            y_cursor += 74

        score_font = assets.get_font(24, bold=True)
        score_surf = score_font.render(self.score_line, True, COLOR_AMBER if self.success else COLOR_TEXT_DARK)
        screen.blit(score_surf, score_surf.get_rect(center=(self.card_rect.centerx, y_cursor + 12)))

        sub_font = assets.get_font(17)
        sub_lines = wrap_text(sub_font, self.subtitle, self.card_rect.width - 60)[:3]
        sub_y = y_cursor + 48
        max_sub_y = self.card_rect.bottom - 88
        for line in sub_lines:
            if sub_y > max_sub_y:
                break
            sub_surf = sub_font.render(line, True, COLOR_TEXT_MUTED)
            screen.blit(sub_surf, sub_surf.get_rect(center=(self.card_rect.centerx, sub_y)))
            sub_y += 24

        mouse_pos = pygame.mouse.get_pos()
        for _, button in self.buttons:
            button.render(screen, assets, mouse_pos)

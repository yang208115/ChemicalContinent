"""Scene transition effects adapted from yang208115/pygame-scene."""

import math
from abc import ABC, abstractmethod
from typing import Literal

import pygame


class Transition(ABC):
    """抽象过渡效果基类。"""

    def __init__(self, duration: float) -> None:
        self.duration = max(duration, 1e-4)
        self.elapsed_time = 0.0
        self.is_complete = False

    @property
    def progress(self) -> float:
        """返回夹紧在 [0.0, 1.0] 的线性进度。"""
        return max(0.0, min(self.elapsed_time / self.duration, 1.0))

    @property
    def eased_progress(self) -> float:
        """返回 smoothstep 缓动进度。"""
        t = self.progress
        return t * t * (3.0 - 2.0 * t)

    def update(self, dt: float) -> None:
        """更新过渡计时并在到达持续时间时标记完成。"""
        self.elapsed_time += max(0.0, dt)
        if self.elapsed_time >= self.duration:
            self.elapsed_time = self.duration
            self.is_complete = True

    @abstractmethod
    def render(
        self,
        screen: pygame.Surface,
        old_scene_surface: pygame.Surface,
        new_scene_surface: pygame.Surface,
    ) -> None:
        """渲染过渡帧。"""


class FadeTransition(Transition):
    """淡入淡出过渡效果（自动适配屏幕尺寸）。"""

    def __init__(self, duration: float = 0.45, color: tuple[int, int, int] = (12, 18, 34)) -> None:
        super().__init__(duration)
        self.color = color
        self._fade_surface: pygame.Surface | None = None

    def _ensure_surface(self, size: tuple[int, int]) -> pygame.Surface:
        if self._fade_surface is None or self._fade_surface.get_size() != size:
            self._fade_surface = pygame.Surface(size)
            self._fade_surface.fill(self.color)
        return self._fade_surface

    def render(
        self,
        screen: pygame.Surface,
        old_scene_surface: pygame.Surface,
        new_scene_surface: pygame.Surface,
    ) -> None:
        p = self.progress
        fade_surface = self._ensure_surface(screen.get_size())

        if p < 0.5:
            alpha = int((p / 0.5) * 255)
            screen.blit(old_scene_surface, (0, 0))
        else:
            alpha = int(((1.0 - p) / 0.5) * 255)
            screen.blit(new_scene_surface, (0, 0))

        fade_surface.set_alpha(max(0, min(alpha, 255)))
        screen.blit(fade_surface, (0, 0))


class SlideTransition(Transition):
    """带缓动的左右滑动过渡效果。"""

    def __init__(self, duration: float = 0.42, direction: Literal["left", "right"] = "left") -> None:
        super().__init__(duration)
        self.direction = direction

    def render(
        self,
        screen: pygame.Surface,
        old_scene_surface: pygame.Surface,
        new_scene_surface: pygame.Surface,
    ) -> None:
        p = self.eased_progress
        width = screen.get_width()

        if self.direction == "left":
            old_x = -p * width
            new_x = width - p * width
        else:
            old_x = p * width
            new_x = -width + p * width

        screen.blit(old_scene_surface, (old_x, 0))
        screen.blit(new_scene_surface, (new_x, 0))


class CircleWipeTransition(Transition):
    """带表面缓存与缓动的圆形擦除过渡效果。"""

    def __init__(self, duration: float = 0.5) -> None:
        super().__init__(duration)
        self._cached_size: tuple[int, int] | None = None
        self._temp_surf: pygame.Surface | None = None
        self._cover_surf: pygame.Surface | None = None

    def _ensure_surfaces(self, size: tuple[int, int]) -> tuple[pygame.Surface, pygame.Surface]:
        if self._cached_size != size or self._temp_surf is None or self._cover_surf is None:
            self._cached_size = size
            self._temp_surf = pygame.Surface(size, pygame.SRCALPHA)
            self._cover_surf = pygame.Surface(size, pygame.SRCALPHA)
        return self._temp_surf, self._cover_surf

    def render(
        self,
        screen: pygame.Surface,
        old_scene_surface: pygame.Surface,
        new_scene_surface: pygame.Surface,
    ) -> None:
        p = self.eased_progress
        width, height = screen.get_size()
        center = (width // 2, height // 2)
        max_radius = math.hypot(center[0], center[1]) + 2.0
        radius = max(0.0, p * max_radius)

        screen.blit(new_scene_surface, (0, 0))
        temp_surf, cover = self._ensure_surfaces((width, height))
        temp_surf.blit(old_scene_surface, (0, 0))
        cover.fill((255, 255, 255, 255))
        pygame.draw.circle(cover, (255, 255, 255, 0), center, int(radius))
        temp_surf.blit(cover, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(temp_surf, (0, 0))

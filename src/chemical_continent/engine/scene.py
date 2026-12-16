"""Abstract base class for scenes, adapted from yang208115/pygame-scene."""

from abc import ABC, abstractmethod

import pygame


class Scene(ABC):
    """抽象场景基类，定义了所有场景必须实现的接口。"""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        """处理用户输入和系统事件。

        返回需要切换的目标场景名称，或者返回 None。
        """

    @abstractmethod
    def update(self, dt: float) -> str | None:
        """更新场景逻辑和状态（dt 为秒级时间增量），可按需返回目标场景名。"""

    @abstractmethod
    def render(self, screen: pygame.Surface) -> None:
        """将场景内容渲染到屏幕上。"""

    def on_enter(self, screen: pygame.Surface) -> None:
        """场景被激活时调用，用于初始化与重置状态。"""

    def on_exit(self) -> None:
        """场景被切换出去时调用，用于清理资源。"""

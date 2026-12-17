"""Scene manager adapted from yang208115/pygame-scene with lifecycle and headless fixes."""

from collections.abc import Callable

import pygame

from chemical_continent.config import FPS, SCENE_QUIT
from chemical_continent.engine.scene import Scene
from chemical_continent.engine.transition import Transition


class SceneManager:
    """场景管理器，负责协调场景的切换、生命周期与过渡动画。"""

    def __init__(self, screen: pygame.Surface, fps: int = FPS) -> None:
        self.screen = screen
        self.fps = fps
        self.scenes: dict[str, Scene] = {}
        self.transition_map: dict[tuple[str, str], Callable[[], Transition]] = {}
        self.current_scene: Scene | None = None
        self.running = True
        self.clock = pygame.time.Clock()
        self.in_transition = False
        self.transition: Transition | None = None
        self.next_scene_name: str | None = None
        self.old_scene_surface = pygame.Surface(screen.get_size())
        self.new_scene_surface = pygame.Surface(screen.get_size())
        self.default_transition: Callable[[], Transition] | None = None

    def add_scene(self, name: str, scene: Scene) -> None:
        """注册一个场景到管理器中。"""
        self.scenes[name] = scene

    def register_transition(
        self,
        from_scene: str,
        to_scene: str,
        factory: Callable[[], Transition],
    ) -> None:
        """注册从 from_scene 切换到 to_scene 时使用的过渡效果。"""
        self.transition_map[(from_scene, to_scene)] = factory

    def register_default_transition(self, factory: Callable[[], Transition]) -> None:
        """注册全局默认过渡效果。"""
        self.default_transition = factory

    def switch_scene(self, name: str) -> None:
        """立即切换到指定名称的场景。"""
        if name == SCENE_QUIT:
            self.running = False
            return
        if name not in self.scenes:
            raise ValueError(f"Scene '{name}' not found.")

        if self.current_scene is not None:
            self.current_scene.on_exit()

        self.current_scene = self.scenes[name]
        self.current_scene.on_enter(self.screen)

    def switch_scene_with_transition(
        self,
        name: str,
        transition_factory: Callable[[], Transition],
    ) -> None:
        """使用过渡动画切换到目标场景，并确保旧场景在进入新场景前执行 on_exit。"""
        if name == SCENE_QUIT:
            self.running = False
            return
        if name not in self.scenes:
            raise ValueError(f"Scene '{name}' not found.")

        size = self.screen.get_size()
        self.old_scene_surface = pygame.Surface(size)
        if self.current_scene is not None:
            self.current_scene.render(self.old_scene_surface)
            self.current_scene.on_exit()

        next_scene = self.scenes[name]
        next_scene.on_enter(self.screen)
        next_scene.update(0.0)

        self.new_scene_surface = pygame.Surface(size)
        next_scene.render(self.new_scene_surface)

        self.transition = transition_factory()
        self.in_transition = True
        self.next_scene_name = name
        self.current_scene = next_scene
        self.transition.render(self.screen, self.old_scene_surface, self.new_scene_surface)

    def _trigger_switch(self, next_scene: str) -> None:
        if next_scene == SCENE_QUIT:
            self.running = False
            return
        if self.current_scene is not None:
            key = (self.current_scene.name, next_scene)
            transition_factory = self.transition_map.get(key) or self.default_transition
        else:
            transition_factory = self.default_transition

        if transition_factory is not None:
            self.switch_scene_with_transition(next_scene, transition_factory)
        else:
            self.switch_scene(next_scene)

    def step(self, dt: float, events: list[pygame.event.Event]) -> None:
        """推进单帧逻辑与渲染，便于主循环及无头测试统一复用。"""
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                try:
                    pygame.display.toggle_fullscreen()
                except pygame.error:
                    pass

        if not self.running:
            return

        if self.in_transition and self.transition is not None:
            self.transition.update(dt)
            self.transition.render(self.screen, self.old_scene_surface, self.new_scene_surface)
            if self.transition.is_complete:
                if self.next_scene_name is not None:
                    self.current_scene = self.scenes[self.next_scene_name]
                self.in_transition = False
                self.transition = None
                self.next_scene_name = None
            return

        if self.current_scene is None:
            return

        next_scene = self.current_scene.handle_events(events)
        if next_scene:
            self._trigger_switch(next_scene)
            return

        next_from_update = self.current_scene.update(dt)
        if next_from_update:
            self._trigger_switch(next_from_update)
            return

        self.current_scene.render(self.screen)

    def run(self, initial_scene: str) -> None:
        """启动游戏主循环，支持过渡效果与安全退出。"""
        self.running = True
        self.switch_scene(initial_scene)

        while self.running:
            dt = min(self.clock.tick(self.fps) / 1000.0, 0.05)
            events = pygame.event.get()
            self.step(dt, events)
            pygame.display.flip()

        if self.current_scene is not None:
            self.current_scene.on_exit()

"""Unit tests for the pygame-scene engine (Scene, SceneManager, Transitions)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from chemical_continent.config import SCENE_QUIT
from chemical_continent.engine import (
    CircleWipeTransition,
    FadeTransition,
    Scene,
    SceneManager,
    SlideTransition,
)


class _DummyScene(Scene):
    def __init__(self, name: str, log: list[str], auto_target: str | None = None) -> None:
        super().__init__(name)
        self.log = log
        self.auto_target = auto_target
        self.next_from_event: str | None = None

    def on_enter(self, screen: pygame.Surface) -> None:
        self.log.append(f"enter:{self.name}")

    def on_exit(self) -> None:
        self.log.append(f"exit:{self.name}")

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        return self.next_from_event

    def update(self, dt: float) -> str | None:
        return self.auto_target

    def render(self, screen: pygame.Surface) -> None:
        screen.fill((20, 30, 40))


@pytest.fixture(scope="module")
def headless_screen() -> pygame.Surface:
    pygame.init()
    screen = pygame.display.set_mode((640, 480))
    yield screen
    pygame.quit()


def test_transition_clamps_progress_and_handles_custom_resolution(headless_screen: pygame.Surface) -> None:
    old_surf = pygame.Surface((640, 480))
    new_surf = pygame.Surface((640, 480))
    for transition in (
        FadeTransition(0.5),
        SlideTransition(0.5, direction="right"),
        CircleWipeTransition(0.5),
    ):
        transition.update(0.25)
        assert 0.0 <= transition.progress <= 1.0
        transition.render(headless_screen, old_surf, new_surf)
        transition.update(1.0)
        assert transition.is_complete
        assert transition.progress == 1.0
        transition.render(headless_screen, old_surf, new_surf)


def test_transition_lifecycle_calls_exit_before_enter_and_supports_self_retry(
    headless_screen: pygame.Surface,
) -> None:
    log: list[str] = []
    manager = SceneManager(headless_screen)
    s1 = _DummyScene("A", log)
    s2 = _DummyScene("B", log)
    manager.add_scene("A", s1)
    manager.add_scene("B", s2)
    manager.register_default_transition(lambda: FadeTransition(0.2))

    manager.switch_scene("A")
    assert log == ["enter:A"]

    # Self-transition must call exit:A before enter:A and NOT fire exit:A again on completion
    s1.next_from_event = "A"
    manager.step(0.016, [])
    s1.next_from_event = None
    assert manager.in_transition
    assert log == ["enter:A", "exit:A", "enter:A"]

    for _ in range(20):
        manager.step(0.02, [])
    assert not manager.in_transition
    assert manager.current_scene is s1
    assert log == ["enter:A", "exit:A", "enter:A"]


def test_update_triggered_transition_and_quit_sentinel(headless_screen: pygame.Surface) -> None:
    log: list[str] = []
    manager = SceneManager(headless_screen)
    s1 = _DummyScene("First", log, auto_target="Second")
    s2 = _DummyScene("Second", log, auto_target=SCENE_QUIT)
    manager.add_scene("First", s1)
    manager.add_scene("Second", s2)

    manager.switch_scene("First")
    manager.step(0.016, [])
    assert manager.current_scene is s2

    manager.step(0.016, [])
    assert not manager.running

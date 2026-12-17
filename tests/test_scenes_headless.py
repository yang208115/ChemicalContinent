"""Headless gameplay and regression tests across all scenes."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from chemical_continent.app import build_manager
from chemical_continent.config import (
    SCENE_ACID_BASE_SALT,
    SCENE_BALANCE_1P,
    SCENE_BALANCE_2P,
    SCENE_BALLOONS_1P,
    SCENE_BALLOONS_2P,
    SCENE_COMMON_NAMES,
    SCENE_ELEMENT_BATTLE_1P,
    SCENE_ELEMENT_BATTLE_2P,
    SCENE_ELEMENT_CLASSIFY,
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCENE_PERIODIC_TABLE,
    SCENE_PROLOGUE,
    SCENE_QA_1P,
    SCENE_QA_2P,
    SCENE_REACTION_MAZE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.scenes.acid_base_salt import _SUBSTANCE_CATEGORY


@pytest.fixture(scope="module")
def game_env():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    manager, assets, state = build_manager(screen)
    yield manager, assets, state, screen
    pygame.quit()


def test_all_scenes_enter_update_render_and_exit_cleanly(game_env) -> None:
    manager, _, _, screen = game_env
    all_scenes = [
        SCENE_PROLOGUE,
        SCENE_MAIN_MENU,
        SCENE_LEVEL_SELECT_1P,
        SCENE_LEVEL_SELECT_2P,
        SCENE_PERIODIC_TABLE,
        SCENE_ELEMENT_CLASSIFY,
        SCENE_BALLOONS_1P,
        SCENE_ACID_BASE_SALT,
        SCENE_QA_1P,
        SCENE_REACTION_MAZE,
        SCENE_COMMON_NAMES,
        SCENE_BALANCE_1P,
        SCENE_ELEMENT_BATTLE_1P,
        SCENE_BALLOONS_2P,
        SCENE_QA_2P,
        SCENE_BALANCE_2P,
        SCENE_ELEMENT_BATTLE_2P,
    ]
    for name in all_scenes:
        manager.switch_scene(name)
        manager.step(0.016, [])
        manager.step(0.05, [])
        assert manager.current_scene is not None
        assert manager.current_scene.name == name
    assert screen.get_size() == (SCREEN_WIDTH, SCREEN_HEIGHT)


def test_periodic_table_completes_when_all_11_placed(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_PERIODIC_TABLE)
    scene = manager.scenes[SCENE_PERIODIC_TABLE]

    slot_by_num = {slot.atomic_number: slot for slot in scene.slots}
    for tile in scene.tiles:
        assert scene.place_tile_on_slot(tile, slot_by_num[tile.atomic_number])

    assert scene.finished
    assert scene.overlay is not None
    assert scene.score == 110


def test_element_classify_completes_all_16_unique_elements(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_ELEMENT_CLASSIFY)
    scene = manager.scenes[SCENE_ELEMENT_CLASSIFY]

    symbols = [card.symbol for card in scene.cards]
    assert len(symbols) == 16
    assert len(set(symbols)) == 16  # no duplicate Hg

    for card in scene.cards:
        assert scene.classify_card(card, card.category, (400, 500))

    assert scene.finished
    assert scene.overlay is not None


def test_balloons_1p_smooth_float_fall_and_keyboard_clear(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_BALLOONS_1P)
    scene = manager.scenes[SCENE_BALLOONS_1P]

    initial_y = scene.lane.balloons[0].y
    # Previously rect.y += 0.6 was truncated to 0; now float y advances at small dt!
    scene.update(1.0 / 60.0)
    assert scene.lane.balloons[0].y > initial_y

    for _ in range(scene.TARGET_SCORE):
        correct_idx = next(i for i, b in enumerate(scene.lane.balloons) if b.is_correct)
        key = pygame.K_1 + correct_idx
        scene.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    assert scene.finished
    assert scene.overlay is not None and scene.overlay.success


def test_acid_base_salt_completes_5_rounds_without_phantom_clicks(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_ACID_BASE_SALT)
    scene = manager.scenes[SCENE_ACID_BASE_SALT]

    for rnd in range(5):
        assert scene.round_index == rnd
        targets = [
            cell
            for cell in scene.cells
            if not cell.is_center and _SUBSTANCE_CATEGORY[cell.text] == scene.current_category
        ]
        assert len(targets) == 4
        for cell in targets:
            assert scene.click_cell(cell)
        assert scene.round_transition_timer is not None
        scene.update(scene.ROUND_DELAY + 0.05)

    assert scene.finished
    assert scene.overlay is not None and scene.overlay.success


def test_qa_1p_and_2p_keyboard_flow(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_QA_1P)
    qa1 = manager.scenes[SCENE_QA_1P]
    for _ in range(qa1.QUESTION_COUNT):
        ans = qa1.player.current_question["answer"]
        qa1.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a if ans else pygame.K_d)])
        qa1.update(qa1.FEEDBACK_PAUSE + 0.05)
    assert qa1.finished
    assert qa1.player.correct_count == qa1.QUESTION_COUNT

    manager.switch_scene(SCENE_QA_2P)
    qa2 = manager.scenes[SCENE_QA_2P]
    for _ in range(qa2.QUESTION_COUNT):
        p1_ans = qa2.players[0].current_question["answer"]
        p2_ans = qa2.players[1].current_question["answer"]
        qa2.handle_events(
            [
                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a if p1_ans else pygame.K_d),
                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT if p2_ans else pygame.K_RIGHT),
            ]
        )
        qa2.update(qa2.FEEDBACK_PAUSE + 0.05)
    assert qa2.finished
    assert qa2.overlay is not None


def test_reaction_maze_both_winning_paths_and_trap(game_env) -> None:
    manager, _, _, _ = game_env
    maze = manager.scenes[SCENE_REACTION_MAZE]

    # Winning Path 1 (lower exit: S -> O2 -> O2 -> KOH)
    manager.switch_scene(SCENE_REACTION_MAZE)
    for node_id in (1, 2, 4, 6):
        assert maze.step_to_node(node_id)
    assert maze.finished and maze.overlay is not None and maze.overlay.success

    # Winning Path 2 (right exit: S -> O2 -> H2O -> O2 -> CuO -> BaCl2)
    manager.switch_scene(SCENE_REACTION_MAZE)
    expected_substances = {
        1: "S",
        2: "SO2",
        7: "H2SO3",
        8: "H2SO4",
        9: "CuSO4",
        11: "BaSO4↓",
    }
    for node_id in (1, 2, 7, 8, 9, 11):
        assert maze.step_to_node(node_id)
        assert maze.current_substance == expected_substances[node_id]
    assert maze.finished and maze.overlay is not None and maze.overlay.success

    # Trap: S -> N2 (fails)
    manager.switch_scene(SCENE_REACTION_MAZE)
    assert maze.step_to_node(1)
    assert not maze.step_to_node(20)
    assert maze.finished and maze.overlay is not None and not maze.overlay.success


def test_balloons_2p_controls_and_timeout(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_BALLOONS_2P)
    b2 = manager.scenes[SCENE_BALLOONS_2P]

    c1 = next(i for i, b in enumerate(b2.lanes[0].balloons) if b.is_correct)
    p1_keys = [pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_f]
    b2.handle_events([pygame.event.Event(pygame.KEYDOWN, key=p1_keys[c1])])
    assert b2.lanes[0].score == 1

    b2.update(b2.ROUND_DURATION + 0.1)
    assert b2.finished
    assert b2.overlay is not None


def test_prologue_layout_fits_inside_card_without_overlap(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_PROLOGUE)
    prologue = manager.scenes[SCENE_PROLOGUE]
    assert prologue._text_bottom_y <= prologue._hint_y - 16
    assert prologue._hint_y < prologue.card_rect.bottom
    assert prologue.skip_button.rect.top >= prologue.card_rect.bottom


def test_tinted_green_balloon_preserves_vibrant_green(game_env) -> None:
    _, assets, _, _ = game_env
    surf = assets.get_tinted_image("balloon.png", (88, 128), (16, 185, 129))
    max_green = 0
    green_dominant_pixels = 0
    w, h = surf.get_size()
    for x in range(w):
        for y in range(h):
            r, g, _b, a = surf.get_at((x, y))
            if a > 128:
                max_green = max(max_green, g)
                if g > r + 60 and g > 140:
                    green_dominant_pixels += 1
    assert max_green > 150
    assert green_dominant_pixels > 500

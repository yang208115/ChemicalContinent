"""Data accuracy and headless gameplay tests for CommonNames, Balance, and ElementBattle."""

import json
import math
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from chemical_continent.app import build_manager
from chemical_continent.config import (
    SCENE_BALANCE_1P,
    SCENE_BALANCE_2P,
    SCENE_COMMON_NAMES,
    SCENE_ELEMENT_BATTLE_1P,
    SCENE_ELEMENT_BATTLE_2P,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.scenes.balance_equation import (
    check_balance_status,
    compute_atom_counts,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "assets" / "data"


@pytest.fixture(scope="module")
def game_env():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    manager, assets, state = build_manager(screen)
    yield manager, assets, state, screen
    pygame.quit()


def test_common_names_dataset_integrity() -> None:
    with (DATA_DIR / "common_names.json").open("r", encoding="utf-8") as f:
        items = json.load(f)

    assert len(items) >= 15
    commons: set[str] = set()
    formulas: set[str] = set()
    for item in items:
        assert item["common"].strip()
        assert item["formula"].strip()
        assert item["chemical_name"].strip()
        assert len(item["note"].strip()) >= 10
        assert item["common"] not in commons
        assert item["formula"] not in formulas
        commons.add(item["common"])
        formulas.add(item["formula"])


def test_balance_equations_mathematically_verified() -> None:
    with (DATA_DIR / "balance_equations.json").open("r", encoding="utf-8") as f:
        equations = json.load(f)

    assert len(equations) == 12
    for eq in equations:
        sol = eq["solution"]
        assert len(sol) == len(eq["reactants"]) + len(eq["products"])
        assert all(isinstance(c, int) and c >= 1 for c in sol)
        assert math.gcd(*sol) == 1
        left, right = compute_atom_counts(eq, sol)
        assert left == right, f"Unbalanced solution for equation {eq['id']}: {left} vs {right}"
        assert check_balance_status(eq, sol) == "balanced"
        assert check_balance_status(eq, [c * 2 for c in sol]) == "not_simplest"


def test_reaction_cards_dataset_integrity() -> None:
    with (DATA_DIR / "reaction_cards.json").open("r", encoding="utf-8") as f:
        scenarios = json.load(f)

    assert len(scenarios) == 16
    attacks = [s for s in scenarios if s["mode"] == "attack"]
    defenses = [s for s in scenarios if s["mode"] == "defense"]
    assert len(attacks) == 8 and len(defenses) == 8

    for sc in scenarios:
        assert sc["enemy"]["formula"].strip()
        assert sc["prompt"].strip()
        cards = sc["cards"]
        assert len(cards) == 4
        correct_cards = [c for c in cards if c["correct"]]
        assert len(correct_cards) == 1
        assert correct_cards[0]["equation"].strip()
        for card in cards:
            assert card["formula"].strip()
            assert card["name"].strip()
            assert card["reason"].strip()


def test_common_names_scene_3_rounds_clear(game_env) -> None:
    manager, _, state, _ = game_env
    manager.switch_scene(SCENE_COMMON_NAMES)
    scene = manager.scenes[SCENE_COMMON_NAMES]

    for rnd in range(scene.ROUNDS):
        assert scene.round_index == rnd
        right_idx_by_id = {c.item_id: idx for idx, c in enumerate(scene.right_cards)}
        for l_idx, l_card in enumerate(scene.left_cards):
            assert scene.try_pair(l_idx, right_idx_by_id[l_card.item_id])
        assert scene.round_complete
        scene.advance_round()

    assert scene.finished
    assert scene.overlay is not None and scene.overlay.success
    assert SCENE_COMMON_NAMES in state.completed_levels


def test_balance_1p_checks_not_simplest_and_clears_6_equations(game_env) -> None:
    manager, _, state, _ = game_env
    manager.switch_scene(SCENE_BALANCE_1P)
    scene = manager.scenes[SCENE_BALANCE_1P]

    for rnd in range(scene.QUESTION_COUNT):
        assert scene.eq_index == rnd
        sol = scene.current_equation["solution"]
        assert scene.set_coeffs([c * 2 for c in sol]) == "not_simplest"
        assert not scene.round_solved

        assert scene.set_coeffs(sol) == "balanced"
        assert scene.round_solved
        scene.advance_equation()

    assert scene.finished
    assert scene.overlay is not None and scene.overlay.success
    assert SCENE_BALANCE_1P in state.completed_levels


def test_balance_2p_race_and_keyboard_controls(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_BALANCE_2P)
    scene = manager.scenes[SCENE_BALANCE_2P]

    for rnd in range(scene.ROUNDS):
        sol = scene.current_equation["solution"]
        winner_side = rnd % 2
        for slot_idx, target in enumerate(sol):
            while scene.sides[winner_side].coeffs[slot_idx] < target:
                scene.adjust_side_coeff(winner_side, slot_idx, 1)
        assert scene.round_winner == winner_side
        scene.advance_round()

    assert scene.finished
    assert scene.overlay is not None
    # P1 won rounds 0, 2, 4 (3 pts); P2 won rounds 1, 3 (2 pts)
    assert scene.sides[0].score == 3
    assert scene.sides[1].score == 2


def test_element_battle_1p_win_and_loss_paths(game_env) -> None:
    manager, _, state, _ = game_env

    # Win path: play 4 correct cards (4 enemy HP -> 0)
    manager.switch_scene(SCENE_ELEMENT_BATTLE_1P)
    battle = manager.scenes[SCENE_ELEMENT_BATTLE_1P]
    while not battle.finished:
        correct_idx = next(c.key_index for c in battle.hand_cards if c.data["correct"])
        assert battle.play_card(correct_idx)
        battle.advance_turn()

    assert battle.overlay is not None and battle.overlay.success
    assert battle.enemy_hp == 0
    assert SCENE_ELEMENT_BATTLE_1P in state.completed_levels

    # Loss path: play 3 wrong cards (3 player HP -> 0)
    manager.switch_scene(SCENE_ELEMENT_BATTLE_1P)
    while not battle.finished:
        wrong_idx = next(c.key_index for c in battle.hand_cards if not c.data["correct"])
        assert not battle.play_card(wrong_idx)
        battle.advance_turn()

    assert battle.overlay is not None and not battle.overlay.success
    assert battle.player_hp == 0


def test_element_battle_2p_8_rounds_classroom_pk(game_env) -> None:
    manager, _, _, _ = game_env
    manager.switch_scene(SCENE_ELEMENT_BATTLE_2P)
    pk = manager.scenes[SCENE_ELEMENT_BATTLE_2P]

    for r in range(pk.TOTAL_ROUNDS):
        assert pk.active_team == (r % 2)
        if pk.active_team == 0:
            idx = next(c.key_index for c in pk.hand_cards if c.data["correct"])
        else:
            idx = next(c.key_index for c in pk.hand_cards if not c.data["correct"])
        pk.play_card(idx)
        pk.advance_turn()

    assert pk.finished
    assert pk.team_scores == [4, 0]
    assert pk.overlay is not None and "红队" in pk.overlay.title

"""Application wiring and entrypoint built with SceneManager."""

import sys

import pygame

from chemical_continent.config import (
    FPS,
    GAME_TITLE,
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
    SINGLE_PLAYER_LEVELS,
    TWO_PLAYER_LEVELS,
)
from chemical_continent.core import AssetManager, GameState
from chemical_continent.engine import (
    CircleWipeTransition,
    FadeTransition,
    SceneManager,
    SlideTransition,
)
from chemical_continent.scenes import (
    AcidBaseSaltScene,
    BalanceEquationOnePlayerScene,
    BalanceEquationTwoPlayerScene,
    BalloonsOnePlayerScene,
    BalloonsTwoPlayerScene,
    CommonNamesScene,
    ElementBattleOnePlayerScene,
    ElementBattleTwoPlayerScene,
    ElementClassifyScene,
    LevelSelectScene,
    MainMenuScene,
    PeriodicTableScene,
    PrologueScene,
    QAOnePlayerScene,
    QATwoPlayerScene,
    ReactionMazeScene,
)


def build_manager(
    screen: pygame.Surface,
    fps: int = FPS,
) -> tuple[SceneManager, AssetManager, GameState]:
    """构建并注册所有场景与过渡效果，返回 (SceneManager, AssetManager, GameState)。"""
    assets = AssetManager()
    state = GameState()
    manager = SceneManager(screen, fps=fps)

    manager.add_scene(SCENE_PROLOGUE, PrologueScene(assets, state))
    manager.add_scene(SCENE_MAIN_MENU, MainMenuScene(assets, state))
    manager.add_scene(SCENE_LEVEL_SELECT_1P, LevelSelectScene(assets, state, mode=1))
    manager.add_scene(SCENE_LEVEL_SELECT_2P, LevelSelectScene(assets, state, mode=2))

    manager.add_scene(SCENE_PERIODIC_TABLE, PeriodicTableScene(assets, state))
    manager.add_scene(SCENE_ELEMENT_CLASSIFY, ElementClassifyScene(assets, state))
    manager.add_scene(SCENE_BALLOONS_1P, BalloonsOnePlayerScene(assets, state))
    manager.add_scene(SCENE_ACID_BASE_SALT, AcidBaseSaltScene(assets, state))
    manager.add_scene(SCENE_QA_1P, QAOnePlayerScene(assets, state))
    manager.add_scene(SCENE_REACTION_MAZE, ReactionMazeScene(assets, state))
    manager.add_scene(SCENE_COMMON_NAMES, CommonNamesScene(assets, state))
    manager.add_scene(SCENE_BALANCE_1P, BalanceEquationOnePlayerScene(assets, state))
    manager.add_scene(SCENE_ELEMENT_BATTLE_1P, ElementBattleOnePlayerScene(assets, state))

    manager.add_scene(SCENE_BALLOONS_2P, BalloonsTwoPlayerScene(assets, state))
    manager.add_scene(SCENE_QA_2P, QATwoPlayerScene(assets, state))
    manager.add_scene(SCENE_BALANCE_2P, BalanceEquationTwoPlayerScene(assets, state))
    manager.add_scene(SCENE_ELEMENT_BATTLE_2P, ElementBattleTwoPlayerScene(assets, state))

    manager.register_default_transition(lambda: FadeTransition(0.36))
    manager.register_transition(
        SCENE_MAIN_MENU,
        SCENE_LEVEL_SELECT_1P,
        lambda: SlideTransition(0.36, direction="left"),
    )
    manager.register_transition(
        SCENE_MAIN_MENU,
        SCENE_LEVEL_SELECT_2P,
        lambda: SlideTransition(0.36, direction="left"),
    )
    manager.register_transition(
        SCENE_LEVEL_SELECT_1P,
        SCENE_MAIN_MENU,
        lambda: SlideTransition(0.36, direction="right"),
    )
    manager.register_transition(
        SCENE_LEVEL_SELECT_2P,
        SCENE_MAIN_MENU,
        lambda: SlideTransition(0.36, direction="right"),
    )

    for lvl in SINGLE_PLAYER_LEVELS:
        manager.register_transition(
            SCENE_LEVEL_SELECT_1P,
            lvl.scene_name,
            lambda: CircleWipeTransition(0.42),
        )
    for lvl in TWO_PLAYER_LEVELS:
        manager.register_transition(
            SCENE_LEVEL_SELECT_2P,
            lvl.scene_name,
            lambda: CircleWipeTransition(0.42),
        )

    return manager, assets, state


def main() -> None:
    """游戏入口函数。"""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(GAME_TITLE)

    manager, assets, _ = build_manager(screen)
    assets.init_audio()
    assets.play_bgm()
    manager.run(SCENE_PROLOGUE)

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()

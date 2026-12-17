"""Project configuration, constants, color palette, and level metadata."""

import sys
from dataclasses import dataclass
from pathlib import Path

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GAME_TITLE = "化学大陆 · Chemical Continent"


def resolve_assets_dir() -> Path:
    """Resolve assets directory for both source checkouts and PyInstaller frozen bundles."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass is not None:
        bundled = Path(meipass) / "assets"
        if bundled.is_dir():
            return bundled
    return Path(__file__).resolve().parents[2] / "assets"


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = resolve_assets_dir()
IMAGES_DIR = ASSETS_DIR / "images"
AUDIO_DIR = ASSETS_DIR / "audio"
DATA_DIR = ASSETS_DIR / "data"

# Scene identifiers
SCENE_PROLOGUE = "Prologue"
SCENE_MAIN_MENU = "MainMenu"
SCENE_LEVEL_SELECT_1P = "LevelSelect1P"
SCENE_LEVEL_SELECT_2P = "LevelSelect2P"

# Single-player level scenes
SCENE_PERIODIC_TABLE = "PeriodicTable"
SCENE_ELEMENT_CLASSIFY = "ElementClassify"
SCENE_BALLOONS_1P = "Balloons1P"
SCENE_ACID_BASE_SALT = "AcidBaseSalt"
SCENE_QA_1P = "QA1P"
SCENE_REACTION_MAZE = "ReactionMaze"
SCENE_COMMON_NAMES = "CommonNames"
SCENE_BALANCE_1P = "Balance1P"
SCENE_ELEMENT_BATTLE_1P = "ElementBattle1P"

# Two-player level scenes
SCENE_BALLOONS_2P = "Balloons2P"
SCENE_QA_2P = "QA2P"
SCENE_BALANCE_2P = "Balance2P"
SCENE_ELEMENT_BATTLE_2P = "ElementBattle2P"

SCENE_QUIT = "__quit__"

# Color palette
COLOR_BG_DARK = (15, 23, 42)
COLOR_BG_SKY = (135, 196, 255)
COLOR_CARD_BG = (255, 255, 255, 235)
COLOR_CARD_SOLID = (248, 250, 252)
COLOR_CARD_BORDER = (203, 213, 225)
COLOR_TEXT_DARK = (15, 23, 42)
COLOR_TEXT_MUTED = (71, 85, 105)
COLOR_TEXT_LIGHT = (248, 250, 252)

COLOR_PRIMARY = (37, 99, 235)
COLOR_PRIMARY_HOVER = (29, 78, 216)
COLOR_SUCCESS = (22, 163, 74)
COLOR_SUCCESS_HOVER = (21, 128, 61)
COLOR_DANGER = (220, 38, 38)
COLOR_DANGER_HOVER = (185, 28, 28)
COLOR_WARNING = (217, 119, 6)
COLOR_AMBER = (245, 158, 11)
COLOR_PURPLE = (124, 58, 237)
COLOR_TEAL = (13, 148, 136)
COLOR_HUD_BG = (15, 23, 42, 205)


@dataclass(frozen=True)
class LevelMeta:
    """Metadata describing a playable level card."""

    scene_name: str
    number: int
    title: str
    subtitle: str
    accent_color: tuple[int, int, int]
    next_scene: str | None = None


SINGLE_PLAYER_LEVELS: tuple[LevelMeta, ...] = (
    LevelMeta(
        scene_name=SCENE_PERIODIC_TABLE,
        number=1,
        title="元素请就位",
        subtitle="将 11 个化学元素拖入周期表空缺位置",
        accent_color=(37, 99, 235),
        next_scene=SCENE_ELEMENT_CLASSIFY,
    ),
    LevelMeta(
        scene_name=SCENE_ELEMENT_CLASSIFY,
        number=2,
        title="元素的秘密",
        subtitle="把 16 种元素按金属、非金属和稀有气体分类",
        accent_color=(13, 148, 136),
        next_scene=SCENE_BALLOONS_1P,
    ),
    LevelMeta(
        scene_name=SCENE_BALLOONS_1P,
        number=3,
        title="我爱化合价",
        subtitle="看清化合价题目，戳中对应的飘落气球",
        accent_color=(217, 119, 6),
        next_scene=SCENE_ACID_BASE_SALT,
    ),
    LevelMeta(
        scene_name=SCENE_ACID_BASE_SALT,
        number=4,
        title="发现酸碱盐",
        subtitle="在九宫格中找出与中心同类的化学物质",
        accent_color=(124, 58, 237),
        next_scene=SCENE_QA_1P,
    ),
    LevelMeta(
        scene_name=SCENE_QA_1P,
        number=5,
        title="化学大挑战",
        subtitle="限时判断化学常识正误并查看解析",
        accent_color=(22, 163, 74),
        next_scene=SCENE_REACTION_MAZE,
    ),
    LevelMeta(
        scene_name=SCENE_REACTION_MAZE,
        number=6,
        title="化学向前冲",
        subtitle="沿能发生反应的物质路线走出反应迷宫",
        accent_color=(225, 29, 72),
        next_scene=SCENE_COMMON_NAMES,
    ),
    LevelMeta(
        scene_name=SCENE_COMMON_NAMES,
        number=7,
        title="俗名连连看",
        subtitle="配对常见物质俗名与化学式，附用途详解",
        accent_color=(8, 145, 178),
        next_scene=SCENE_BALANCE_1P,
    ),
    LevelMeta(
        scene_name=SCENE_BALANCE_1P,
        number=8,
        title="天平配平工坊",
        subtitle="观察天平与原子守恒，调出最简配平系数",
        accent_color=(234, 88, 12),
        next_scene=SCENE_ELEMENT_BATTLE_1P,
    ),
    LevelMeta(
        scene_name=SCENE_ELEMENT_BATTLE_1P,
        number=9,
        title="元素之战 · 卡牌",
        subtitle="攻防轮转反应卡牌对决，掌握反应规律",
        accent_color=(79, 70, 229),
        next_scene=None,
    ),
)

TWO_PLAYER_LEVELS: tuple[LevelMeta, ...] = (
    LevelMeta(
        scene_name=SCENE_BALLOONS_2P,
        number=1,
        title="我爱化合价 · 双人战",
        subtitle="P1: A/S/D/F  |  P2: J/K/L/;  或鼠标点击",
        accent_color=(217, 119, 6),
        next_scene=SCENE_QA_2P,
    ),
    LevelMeta(
        scene_name=SCENE_QA_2P,
        number=2,
        title="化学大挑战 · 双人战",
        subtitle="P1: A(对)/D(错)  |  P2: 左(对)/右(错)  或点击",
        accent_color=(37, 99, 235),
        next_scene=SCENE_BALANCE_2P,
    ),
    LevelMeta(
        scene_name=SCENE_BALANCE_2P,
        number=3,
        title="天平配平 · 双人竞速",
        subtitle="P1: A/D切槽 W/S调数  |  P2: ←/→ ↑/↓ 或点击",
        accent_color=(234, 88, 12),
        next_scene=SCENE_ELEMENT_BATTLE_2P,
    ),
    LevelMeta(
        scene_name=SCENE_ELEMENT_BATTLE_2P,
        number=4,
        title="元素之战 · 课堂PK",
        subtitle="红蓝两队轮流攻防出牌，附方程式讲解",
        accent_color=(79, 70, 229),
        next_scene=None,
    ),
)

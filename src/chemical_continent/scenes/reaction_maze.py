"""Level 6 (1P): Chemical reaction pathfinding maze (化学向前冲)."""

import math
from dataclasses import dataclass

import pygame

from chemical_continent.config import (
    COLOR_AMBER,
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    SCENE_COMMON_NAMES,
    SCENE_LEVEL_SELECT_1P,
    SCENE_MAIN_MENU,
    SCENE_REACTION_MAZE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, render_formula
from chemical_continent.engine import Scene
from chemical_continent.ui import ParticleSystem, ResultOverlay, TopBar, draw_rounded_card


@dataclass(frozen=True)
class MazeStepEdge:
    """从一个节点点击下一个试剂节点的反应边。"""

    target_node: int
    next_substance: str | None  # None 表示无法反应导致失败
    equation: str
    explanation: str
    is_win: bool = False


@dataclass(frozen=True)
class MazeNode:
    node_id: int
    pos: tuple[int, int]
    reagent: str
    edges: tuple[MazeStepEdge, ...] = ()


# 精确对应原版 maze.py 里的迷宫路径和 14 个路口位置
_MAZE_NODES: dict[int, MazeNode] = {
    0: MazeNode(
        node_id=0,
        pos=(62, 514),
        reagent="起点",
        edges=(
            MazeStepEdge(
                target_node=1,
                next_substance="S",
                equation="拾取单质硫 S，准备出发探索化学迷宫！",
                explanation="S 在常温下为淡黄色固体，可通过燃烧和氧化沿着迷宫推进。",
            ),
        ),
    ),
    1: MazeNode(
        node_id=1,
        pos=(115, 494),
        reagent="S",
        edges=(
            MazeStepEdge(
                target_node=2,
                next_substance="SO2",
                equation="S + O2 ==点燃== SO2",
                explanation="硫在氧气中燃烧生成二氧化硫 SO2！",
            ),
            MazeStepEdge(
                target_node=20,
                next_substance=None,
                equation="S + N2 → 不反应",
                explanation="氮气化学性质很稳定，硫与氮气不反应，迷失方向！",
            ),
        ),
    ),
    2: MazeNode(
        node_id=2,
        pos=(178, 412),
        reagent="O2",
        edges=(
            MazeStepEdge(
                target_node=3,
                next_substance="Na2SO3",
                equation="SO2 + 2NaOH = Na2SO3 + H2O",
                explanation="生成了亚硫酸钠 Na2SO3（此路线通向死胡同，继续尝试反应会受阻哦）",
            ),
            MazeStepEdge(
                target_node=4,
                next_substance="SO3",
                equation="2SO2 + O2 ⇌ 2SO3 (催化剂/加热)",
                explanation="二氧化硫催化氧化生成三氧化硫 SO3，距离下出口只有一步！",
            ),
            MazeStepEdge(
                target_node=7,
                next_substance="H2SO3",
                equation="SO2 + H2O ⇌ H2SO3",
                explanation="二氧化硫溶于水生成亚硫酸 H2SO3，进入上方主路！",
            ),
            MazeStepEdge(
                target_node=21,
                next_substance=None,
                equation="SO2 + 浓H2SO4 → 不反应",
                explanation="浓硫酸不能氧化二氧化硫（二者中 S 相邻价态不归中），无法通行！",
            ),
        ),
    ),
    3: MazeNode(
        node_id=3,
        pos=(296, 514),
        reagent="NaOH",
        edges=(
            MazeStepEdge(
                target_node=4,
                next_substance=None,
                equation="Na2SO3 + O2 (干燥条件下) / 误入死路",
                explanation="亚硫酸钠无法按正确迷宫路线反应至出口，挑战失败！",
            ),
            MazeStepEdge(
                target_node=6,
                next_substance=None,
                equation="Na2SO3 + KOH → 不反应（无沉淀/气体/水生成）",
                explanation="两类碱/盐之间不符合复分解条件，无法反应出迷宫！",
            ),
        ),
    ),
    4: MazeNode(
        node_id=4,
        pos=(420, 418),
        reagent="O2",
        edges=(
            MazeStepEdge(
                target_node=6,
                next_substance="K2SO4",
                equation="SO3 + 2KOH = K2SO4 + H2O",
                explanation="三氧化硫作为酸性氧化物与碱 KOH 反应生成硫酸钾，成功冲出下出口！",
                is_win=True,
            ),
        ),
    ),
    6: MazeNode(
        node_id=6,
        pos=(618, 522),
        reagent="KOH",
    ),
    7: MazeNode(
        node_id=7,
        pos=(432, 376),
        reagent="H2O",
        edges=(
            MazeStepEdge(
                target_node=8,
                next_substance="H2SO4",
                equation="2H2SO3 + O2 = 2H2SO4",
                explanation="亚硫酸在空气中容易被氧气氧化为强酸硫酸 H2SO4！",
            ),
            MazeStepEdge(
                target_node=22,
                next_substance=None,
                equation="H2SO3 + AgCl → 不反应",
                explanation="AgCl 难溶于水且不与弱酸亚硫酸反应，路线受阻！",
            ),
            MazeStepEdge(
                target_node=23,
                next_substance=None,
                equation="H2SO3 + CO2 → 不反应",
                explanation="两种酸性物质之间无法发生反应，路线受阻！",
            ),
        ),
    ),
    8: MazeNode(
        node_id=8,
        pos=(678, 316),
        reagent="O2",
        edges=(
            MazeStepEdge(
                target_node=9,
                next_substance="CuSO4",
                equation="H2SO4 + CuO = CuSO4 + H2O",
                explanation="稀硫酸溶解黑色氧化铜，得到蓝色硫酸铜溶液！",
            ),
        ),
    ),
    9: MazeNode(
        node_id=9,
        pos=(628, 232),
        reagent="CuO",
        edges=(
            MazeStepEdge(
                target_node=11,
                next_substance="BaSO4↓",
                equation="CuSO4 + BaCl2 = BaSO4↓ + CuCl2",
                explanation="生成白色硫酸钡沉淀，成功打通右出口通关迷宫！",
                is_win=True,
            ),
            MazeStepEdge(
                target_node=24,
                next_substance=None,
                equation="CuSO4 + O2 → 不反应",
                explanation="硫酸铜已是稳定高价化合物，不与氧气反应，挑战失败！",
            ),
        ),
    ),
    11: MazeNode(
        node_id=11,
        pos=(640, 128),
        reagent="BaCl2",
    ),
    # Dead-end / trap reagent markers
    20: MazeNode(node_id=20, pos=(115, 326), reagent="N2"),
    21: MazeNode(node_id=21, pos=(130, 198), reagent="浓H2SO4"),
    22: MazeNode(node_id=22, pos=(432, 234), reagent="AgCl"),
    23: MazeNode(node_id=23, pos=(548, 282), reagent="CO2"),
    24: MazeNode(node_id=24, pos=(308, 178), reagent="O2"),
}


class ReactionMazeScene(Scene):
    """第 6 关：化学向前冲迷宫。根据当前物质选择合适的下一步反应试剂，走出两条出口之一！"""

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_REACTION_MAZE)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 6 关 · 化学向前冲")
        self.particles = ParticleSystem()
        self.current_node_id = 0
        self.current_substance = "未拾取（请先点击 S）"
        self.visited_nodes: set[int] = set()
        self.score = 0
        self.steps_taken = 0
        self.banner_text = "点击起点旁的「S」开始化学反应闯关！"
        self.banner_color = COLOR_PRIMARY
        self.anim_pos: list[float] = [62.0, 514.0]
        self.anim_target: tuple[float, float] = (62.0, 514.0)
        self.pulse_time = 0.0
        self.finished = False
        self.overlay: ResultOverlay | None = None

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.particles.clear()
        self.current_node_id = 0
        self.current_substance = "未拾取"
        self.visited_nodes = {0}
        self.score = 0
        self.steps_taken = 0
        self.banner_text = "请点击「S」出发，随后沿可发生反应的试剂节点走向出口！"
        self.banner_color = COLOR_PRIMARY
        start_pos = _MAZE_NODES[0].pos
        self.anim_pos = [float(start_pos[0]), float(start_pos[1])]
        self.anim_target = (float(start_pos[0]), float(start_pos[1]))
        self.pulse_time = 0.0
        self.finished = False
        self.overlay = None

    def _node_pill_rect(self, node: MazeNode) -> pygame.Rect:
        w = max(54, len(node.reagent) * 14 + 18)
        return pygame.Rect(node.pos[0] - w // 2, node.pos[1] - 18, w, 36)

    def step_to_node(self, target_node_id: int) -> bool:
        """从当前节点尝试前往指定相邻试剂节点，返回 True 表示反应成功。"""
        if self.finished:
            return False
        current = _MAZE_NODES[self.current_node_id]
        edge = next((e for e in current.edges if e.target_node == target_node_id), None)
        if edge is None:
            return False

        target = _MAZE_NODES[target_node_id]
        self.anim_target = (float(target.pos[0]), float(target.pos[1]))
        self.steps_taken += 1

        if edge.next_substance is None:
            self.banner_text = f"{edge.equation} —— {edge.explanation}"
            self.banner_color = COLOR_DANGER
            self.particles.emit_burst(target.pos, COLOR_DANGER, count=18)
            self._finish(False, edge.explanation)
            return False

        self.current_node_id = target_node_id
        self.visited_nodes.add(target_node_id)
        self.current_substance = edge.next_substance
        self.score += 15
        self.banner_text = f"{edge.equation}   |   {edge.explanation}"
        self.banner_color = COLOR_SUCCESS
        self.particles.emit_burst(target.pos, COLOR_SUCCESS, count=16)

        if edge.is_win:
            self._finish(True, edge.explanation)
        return True

    def _finish(self, cleared: bool, reason: str) -> None:
        self.finished = True
        stars = 3 if cleared else 0
        self.state.record_result(SCENE_REACTION_MAZE, self.score, stars, cleared)
        if cleared:
            self.overlay = ResultOverlay(
                title="成功冲出化学迷宫！",
                subtitle=reason,
                score_line=f"反应得分：{self.score} 分（产物 {self.current_substance}）",
                success=True,
                stars=stars,
                next_scene=SCENE_COMMON_NAMES,
                back_scene=SCENE_LEVEL_SELECT_1P,
                menu_scene=SCENE_MAIN_MENU,
            )
        else:
            self.overlay = ResultOverlay(
                title="反应受阻，闯关失败！",
                subtitle=reason,
                score_line=f"当前得分：{self.score} 分（可点击重玩再探另一条路线）",
                success=False,
                stars=0,
                next_scene=None,
                back_scene=SCENE_LEVEL_SELECT_1P,
                menu_scene=SCENE_MAIN_MENU,
            )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_1P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_REACTION_MAZE
                if action == "next":
                    return SCENE_COMMON_NAMES
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                current = _MAZE_NODES[self.current_node_id]
                for edge in current.edges:
                    node = _MAZE_NODES[edge.target_node]
                    if self._node_pill_rect(node).collidepoint(event.pos):
                        self.step_to_node(edge.target_node)
                        break
        return None

    def update(self, dt: float) -> str | None:
        self.pulse_time += dt
        self.particles.update(dt)
        # Smooth interpolation of player marker toward current node
        lerp = min(1.0, dt * 10.0)
        self.anim_pos[0] += (self.anim_target[0] - self.anim_pos[0]) * lerp
        self.anim_pos[1] += (self.anim_target[1] - self.anim_pos[1]) * lerp
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        maze_bg = self.assets.get_image("maze_bg.png", size=(640, 480), alpha=True)
        maze_lines = self.assets.get_image("maze.png", size=(640, 480), alpha=True)
        screen.blit(maze_bg, (80, 60))
        screen.blit(maze_lines, (80, 60))

        current = _MAZE_NODES[self.current_node_id]
        reachable_ids = {edge.target_node for edge in current.edges}
        mouse_pos = pygame.mouse.get_pos()

        # Draw guide connectors from current node to candidate next junctions
        for edge in current.edges:
            target = _MAZE_NODES[edge.target_node]
            pygame.draw.line(
                screen,
                COLOR_AMBER,
                (int(self.anim_pos[0]), int(self.anim_pos[1])),
                target.pos,
                3,
            )

        # Draw reagent junction pills
        pulse = (math.sin(self.pulse_time * 5.0) + 1.0) * 0.5
        for node_id, node in _MAZE_NODES.items():
            if node_id == 0:
                continue
            rect = self._node_pill_rect(node)
            is_reachable = node_id in reachable_ids
            is_visited = node_id in self.visited_nodes

            if is_reachable:
                hovered = rect.collidepoint(mouse_pos)
                border_w = 3 if hovered else 2
                border_col = (245, 158, 11) if hovered else (217, 119, 6)
                glow_rect = rect.inflate(int(6 * pulse), int(6 * pulse))
                pygame.draw.rect(screen, (254, 240, 138), glow_rect, width=2, border_radius=12)
                draw_rounded_card(screen, rect, (255, 251, 235), border_col, radius=10, border_width=border_w)
                fg = COLOR_TEXT_DARK
            elif is_visited:
                draw_rounded_card(screen, rect, (220, 252, 231, 210), COLOR_SUCCESS, radius=10, border_width=2, shadow=False)
                fg = COLOR_SUCCESS
            else:
                draw_rounded_card(screen, rect, (255, 255, 255, 215), (148, 163, 184), radius=10, border_width=1, shadow=False)
                fg = COLOR_TEXT_MUTED

            f_surf = render_formula(self.assets, node.reagent, 17, fg, bold=is_reachable)
            screen.blit(f_surf, f_surf.get_rect(center=rect.center))

        # Player token with dynamic substance pill badge
        px, py = int(self.anim_pos[0]), int(self.anim_pos[1])
        badge_text = self.current_substance if self.current_node_id > 0 else "Go"
        sub_surf = render_formula(self.assets, badge_text, 13, COLOR_TEXT_LIGHT, bold=True)
        pill_w = max(36, sub_surf.get_width() + 14)
        pill_rect = pygame.Rect(px - pill_w // 2, py - 14, pill_w, 28)
        draw_rounded_card(screen, pill_rect, COLOR_PRIMARY, (255, 255, 255), radius=14, border_width=2)
        screen.blit(sub_surf, sub_surf.get_rect(center=pill_rect.center))

        # Bottom equation banner
        banner_rect = pygame.Rect(40, 546, SCREEN_WIDTH - 80, 42)
        draw_rounded_card(screen, banner_rect, (15, 23, 42, 224), self.banner_color, radius=12, border_width=2)
        b_font = self.assets.get_font(15, bold=True)
        b_surf = b_font.render(self.banner_text, True, COLOR_TEXT_LIGHT)
        if b_surf.get_width() > banner_rect.width - 24:
            b_font = self.assets.get_font(13, bold=True)
            b_surf = b_font.render(self.banner_text, True, COLOR_TEXT_LIGHT)
        screen.blit(b_surf, b_surf.get_rect(center=banner_rect.center))

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"当前物质: {self.current_substance}",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

"""Level 3 (1P) & Level 1 (2P): Valence balloon-popping scenes (我爱化合价)."""

import random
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
    SCENE_ACID_BASE_SALT,
    SCENE_BALLOONS_1P,
    SCENE_BALLOONS_2P,
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCENE_QA_2P,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, render_formula
from chemical_continent.engine import Scene
from chemical_continent.ui import (
    ParticleSystem,
    ResultOverlay,
    ToastMessage,
    TopBar,
    draw_rounded_card,
)

_BALLOON_TINTS: tuple[tuple[int, int, int], ...] = (
    (239, 68, 68),
    (59, 130, 246),
    (16, 185, 129),
    (245, 158, 11),
)


@dataclass
class FallingBalloon:
    """使用浮点坐标平稳下落的化合价气球，彻底消除 pygame.Rect 整数截断 Bug。"""

    label: str
    is_correct: bool
    lane_index: int
    key_badge: str
    x: float
    y: float
    width: int
    height: int
    tint: tuple[int, int, int]

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)

    @property
    def center(self) -> tuple[float, float]:
        return (self.x + self.width / 2.0, self.y + self.height / 2.0)


@dataclass
class _LaneState:
    """单边（1P 为全局，2P 为左/右半区）独立题波、积分、速度状态。"""

    score: int = 0
    mistakes: int = 0
    speed: float = 62.0
    question_prompt: str = ""
    correct_answer: str = ""
    explanation: str = ""
    balloons: list[FallingBalloon] = None  # type: ignore[assignment]
    feedback_text: str = ""
    feedback_color: tuple[int, int, int] = COLOR_PRIMARY
    feedback_timer: float = 0.0

    def __post_init__(self) -> None:
        if self.balloons is None:
            self.balloons = []


def _render_fitted_formula(
    assets: AssetManager,
    text: str,
    max_width: int,
    base_size: int,
    color: tuple[int, int, int],
) -> pygame.Surface:
    size = base_size
    surf = render_formula(assets, text, size, color, bold=True)
    while surf.get_width() > max_width and size > 14:
        size -= 2
        surf = render_formula(assets, text, size, color, bold=True)
    return surf


def _spawn_wave(
    data: dict,
    lane_xs: list[int],
    balloon_size: tuple[int, int],
    key_badges: tuple[str, ...],
    lane: _LaneState,
    start_y: float = 66.0,
) -> None:
    q = random.choice(data["questions"])
    answer = q["answer"]
    pool = [opt for opt in data["distractor_pool"] if opt != answer]
    options = [answer, *random.sample(pool, 3)]
    random.shuffle(options)

    tints = list(_BALLOON_TINTS)
    random.shuffle(tints)

    lane.question_prompt = q["prompt"]
    lane.correct_answer = answer
    lane.explanation = q.get("explanation", "")
    lane.balloons = [
        FallingBalloon(
            label=opt,
            is_correct=(opt == answer),
            lane_index=idx,
            key_badge=key_badges[idx],
            x=float(lane_xs[idx]),
            y=start_y,
            width=balloon_size[0],
            height=balloon_size[1],
            tint=tints[idx],
        )
        for idx, opt in enumerate(options)
    ]


class BalloonsOnePlayerScene(Scene):
    """单人第 3 关：我爱化合价（无多线程、dt 浮点下落、键盘 1~4 + 鼠标点击）。"""

    TARGET_SCORE = 10
    MAX_LIVES = 3
    FALL_LIMIT_Y = 472.0

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_BALLOONS_1P)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 3 关 · 我爱化合价")
        self.toast = ToastMessage()
        self.particles = ParticleSystem()
        self.lane = _LaneState()
        self.lives = self.MAX_LIVES
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self._data: dict = {}
        self._balloon_size = (88, 128)
        self._lane_xs = [92, 266, 440, 614]

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self._data = self.assets.load_json("valence_questions.json")
        self.toast.clear()
        self.particles.clear()
        self.lives = self.MAX_LIVES
        self.finished = False
        self.overlay = None
        self.lane = _LaneState(speed=62.0)
        self.spawn_next_wave()

    def spawn_next_wave(self) -> None:
        _spawn_wave(
            self._data,
            self._lane_xs,
            self._balloon_size,
            ("1", "2", "3", "4"),
            self.lane,
            start_y=70.0,
        )

    def select_balloon(self, balloon: FallingBalloon) -> bool:
        """响应玩家点击或按键选择某个气球，返回是否命中正确答案。"""
        if self.finished:
            return False
        if balloon.is_correct:
            self.lane.score += 1
            self.lane.speed = min(115.0, 62.0 + self.lane.score * 5.5)
            self.particles.emit_burst(balloon.center, COLOR_SUCCESS, count=18)
            self.toast.show(f"答对了！{self.lane.explanation}", COLOR_SUCCESS, 1.8)
            if self.lane.score >= self.TARGET_SCORE:
                self._finish(True)
            else:
                self.spawn_next_wave()
            return True

        self.lives -= 1
        self.lane.mistakes += 1
        self.particles.emit_burst(balloon.center, COLOR_DANGER, count=14)
        self.toast.show(
            f"点错了（应选 {self.lane.correct_answer}）：{self.lane.explanation}",
            COLOR_DANGER,
            2.2,
        )
        if self.lives <= 0:
            self._finish(False)
        else:
            self.spawn_next_wave()
        return False

    def _finish(self, cleared: bool) -> None:
        self.finished = True
        stars = (3 if self.lives == 3 else (2 if self.lives == 2 else 1)) if cleared else 0
        final_points = self.lane.score * 10 + self.lives * 5
        self.state.record_result(SCENE_BALLOONS_1P, final_points, stars, cleared)
        if cleared:
            self.overlay = ResultOverlay(
                title="化合价挑战通关！",
                subtitle=f"连续命中 {self.TARGET_SCORE} 题，剩余生命 {self.lives}/{self.MAX_LIVES}",
                score_line=f"关卡积分：{final_points} 分",
                success=True,
                stars=stars,
                next_scene=SCENE_ACID_BASE_SALT,
                back_scene=SCENE_LEVEL_SELECT_1P,
                menu_scene=SCENE_MAIN_MENU,
            )
        else:
            self.overlay = ResultOverlay(
                title="生命耗尽，再来一次吧！",
                subtitle=f"已答对 {self.lane.score}/{self.TARGET_SCORE} 题，注意气球下落速度",
                score_line=f"本局答对：{self.lane.score} 题",
                success=False,
                stars=0,
                next_scene=None,
                back_scene=SCENE_LEVEL_SELECT_1P,
                menu_scene=SCENE_MAIN_MENU,
            )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        key_map = {
            pygame.K_1: 0,
            pygame.K_2: 1,
            pygame.K_3: 2,
            pygame.K_4: 3,
        }
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_1P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_BALLOONS_1P
                if action == "next":
                    return SCENE_ACID_BASE_SALT
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return SCENE_LEVEL_SELECT_1P
                if event.key in key_map:
                    idx = key_map[event.key]
                    if 0 <= idx < len(self.lane.balloons):
                        self.select_balloon(self.lane.balloons[idx])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for balloon in self.lane.balloons:
                    if balloon.rect.collidepoint(event.pos):
                        self.select_balloon(balloon)
                        break
        return None

    def update(self, dt: float) -> str | None:
        self.toast.update(dt)
        self.particles.update(dt)
        if self.finished:
            return None

        for balloon in self.lane.balloons:
            balloon.y += self.lane.speed * dt

        if self.lane.balloons and self.lane.balloons[0].y + self._balloon_size[1] >= self.FALL_LIMIT_Y:
            self.lives -= 1
            self.lane.mistakes += 1
            self.toast.show(
                f"超时未作答！正确答案是 {self.lane.correct_answer}",
                COLOR_DANGER,
                2.0,
            )
            if self.lives <= 0:
                self._finish(False)
            else:
                self.spawn_next_wave()
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        # Fall danger line & progress bar
        if self.lane.balloons:
            ratio = max(
                0.0,
                min(
                    1.0,
                    (self.lane.balloons[0].y - 70.0)
                    / max(1.0, self.FALL_LIMIT_Y - self._balloon_size[1] - 70.0),
                ),
            )
        else:
            ratio = 0.0
        bar_rect = pygame.Rect(210, 66, 380, 12)
        pygame.draw.rect(screen, (226, 232, 240), bar_rect, border_radius=6)
        fill_w = max(8, int(bar_rect.width * ratio))
        bar_col = COLOR_DANGER if ratio > 0.78 else COLOR_AMBER
        pygame.draw.rect(screen, bar_col, (bar_rect.x, bar_rect.y, fill_w, bar_rect.height), border_radius=6)

        pygame.draw.line(screen, (248, 113, 113), (36, int(self.FALL_LIMIT_Y)), (SCREEN_WIDTH - 36, int(self.FALL_LIMIT_Y)), 2)

        ans_font = self.assets.get_font(28, bold=True)
        badge_font = self.assets.get_font(13, bold=True)
        for b in self.lane.balloons:
            sprite = self.assets.get_tinted_image("balloon.png", self._balloon_size, b.tint)
            r = b.rect
            screen.blit(sprite, r.topleft)
            lbl = ans_font.render(b.label, True, (255, 255, 255))
            screen.blit(lbl, lbl.get_rect(center=(r.centerx, r.y + int(r.height * 0.43))))
            badge_box = pygame.Rect(r.centerx - 14, r.bottom - 22, 28, 20)
            pygame.draw.rect(screen, (15, 23, 42), badge_box, border_radius=6)
            bs = badge_font.render(b.key_badge, True, COLOR_TEXT_LIGHT)
            screen.blit(bs, bs.get_rect(center=badge_box.center))

        # Question panel
        q_rect = pygame.Rect(50, 486, SCREEN_WIDTH - 100, 92)
        draw_rounded_card(screen, q_rect, (255, 255, 255, 242), COLOR_PRIMARY, radius=14, border_width=2)
        prompt_surf = _render_fitted_formula(self.assets, self.lane.question_prompt, q_rect.width - 36, 24, COLOR_TEXT_DARK)
        screen.blit(prompt_surf, prompt_surf.get_rect(center=(q_rect.centerx, q_rect.y + 34)))
        sub_hint = self.assets.get_font(14).render(
            "操作提示：鼠标直接点击气球，或按键盘数字键 [1] [2] [3] [4]",
            True,
            COLOR_TEXT_MUTED,
        )
        screen.blit(sub_hint, sub_hint.get_rect(center=(q_rect.centerx, q_rect.bottom - 20)))

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"进度: {self.lane.score}/{self.TARGET_SCORE}",
            extra_text=f"生命: {'♥' * max(0, self.lives)}{'♡' * max(0, self.MAX_LIVES - self.lives)}",
        )
        self.toast.render(screen, self.assets, y=84)
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)


class BalloonsTwoPlayerScene(Scene):
    """双人对战第 1 关：我爱化合价（分屏竞赛 + 独立题波 + P1 A/S/D/F & P2 J/K/L/;）。"""

    ROUND_DURATION = 60.0
    FALL_LIMIT_Y = 472.0

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_BALLOONS_2P)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("双人第 1 关 · 我爱化合价")
        self.particles = ParticleSystem()
        self.lanes: list[_LaneState] = [_LaneState(), _LaneState()]
        self.time_left = self.ROUND_DURATION
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self._data: dict = {}
        self._balloon_size = (68, 98)
        self._left_xs = [24, 114, 204, 294]
        self._right_xs = [424, 514, 604, 694]

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self._data = self.assets.load_json("valence_questions.json")
        self.particles.clear()
        self.time_left = self.ROUND_DURATION
        self.finished = False
        self.overlay = None
        self.lanes = [_LaneState(speed=58.0), _LaneState(speed=58.0)]
        self._spawn_side(0)
        self._spawn_side(1)

    def _spawn_side(self, side: int) -> None:
        xs = self._left_xs if side == 0 else self._right_xs
        badges = ("A", "S", "D", "F") if side == 0 else ("J", "K", "L", ";")
        _spawn_wave(self._data, xs, self._balloon_size, badges, self.lanes[side], start_y=78.0)

    def select_side_balloon(self, side: int, idx: int) -> bool:
        if self.finished or not (0 <= idx < len(self.lanes[side].balloons)):
            return False
        lane = self.lanes[side]
        opponent = self.lanes[1 - side]
        balloon = lane.balloons[idx]
        if balloon.is_correct:
            lane.score += 1
            opponent.speed = min(135.0, opponent.speed + 4.0)
            lane.feedback_text = "命中！+1"
            lane.feedback_color = COLOR_SUCCESS
            lane.feedback_timer = 1.0
            self.particles.emit_burst(balloon.center, COLOR_SUCCESS, count=14)
        else:
            lane.score -= 1
            lane.mistakes += 1
            lane.feedback_text = f"错了（{lane.correct_answer}）-1"
            lane.feedback_color = COLOR_DANGER
            lane.feedback_timer = 1.2
            self.particles.emit_burst(balloon.center, COLOR_DANGER, count=12)

        self._spawn_side(side)
        return balloon.is_correct

    def _finish(self) -> None:
        self.finished = True
        p1, p2 = self.lanes[0].score, self.lanes[1].score
        best = max(p1, p2, 0)
        self.state.record_result(SCENE_BALLOONS_2P, best, 3 if best >= 5 else 1, True)
        if p1 > p2:
            title = "玩家 1 (左侧) 获胜！"
        elif p2 > p1:
            title = "玩家 2 (右侧) 获胜！"
        else:
            title = "双人势均力敌 · 平局！"

        self.overlay = ResultOverlay(
            title=title,
            subtitle="时间到！点击“下一关”进入双人化学大挑战",
            score_line=f"玩家 1: {p1} 分   VS   玩家 2: {p2} 分",
            success=True,
            stars=0,
            next_scene=SCENE_QA_2P,
            back_scene=SCENE_LEVEL_SELECT_2P,
            menu_scene=SCENE_MAIN_MENU,
        )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        p1_keys = {pygame.K_a: 0, pygame.K_s: 1, pygame.K_d: 2, pygame.K_f: 3}
        p2_keys = {pygame.K_j: 0, pygame.K_k: 1, pygame.K_l: 2, pygame.K_SEMICOLON: 3}
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_2P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_BALLOONS_2P
                if action == "next":
                    return SCENE_QA_2P
                if action == "back":
                    return SCENE_LEVEL_SELECT_2P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return SCENE_LEVEL_SELECT_2P
                if event.key in p1_keys:
                    self.select_side_balloon(0, p1_keys[event.key])
                elif event.key in p2_keys:
                    self.select_side_balloon(1, p2_keys[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for side in (0, 1):
                    for idx, balloon in enumerate(self.lanes[side].balloons):
                        if balloon.rect.collidepoint(event.pos):
                            self.select_side_balloon(side, idx)
                            break
        return None

    def update(self, dt: float) -> str | None:
        self.particles.update(dt)
        if self.finished:
            return None

        self.time_left = max(0.0, self.time_left - dt)
        for side, lane in enumerate(self.lanes):
            if lane.feedback_timer > 0.0:
                lane.feedback_timer = max(0.0, lane.feedback_timer - dt)
            for balloon in lane.balloons:
                balloon.y += lane.speed * dt
            if lane.balloons and lane.balloons[0].y + self._balloon_size[1] >= self.FALL_LIMIT_Y:
                lane.score -= 1
                lane.feedback_text = f"漏答（{lane.correct_answer}）-1"
                lane.feedback_color = COLOR_DANGER
                lane.feedback_timer = 1.1
                self._spawn_side(side)

        if self.time_left <= 0.0:
            self._finish()
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        # Divider
        pygame.draw.line(screen, (30, 41, 59), (400, 56), (400, SCREEN_HEIGHT), 4)
        pygame.draw.line(screen, (248, 113, 113), (12, int(self.FALL_LIMIT_Y)), (392, int(self.FALL_LIMIT_Y)), 2)
        pygame.draw.line(screen, (248, 113, 113), (408, int(self.FALL_LIMIT_Y)), (788, int(self.FALL_LIMIT_Y)), 2)

        ans_font = self.assets.get_font(22, bold=True)
        badge_font = self.assets.get_font(12, bold=True)
        hdr_font = self.assets.get_font(16, bold=True)

        for side, lane in enumerate(self.lanes):
            x_base = 12 if side == 0 else 412
            pill = pygame.Rect(x_base, 64, 376, 30)
            draw_rounded_card(screen, pill, (255, 255, 255, 224), COLOR_PRIMARY, radius=10, shadow=False)
            p_lbl = f"玩家 {side + 1} · 得分: {lane.score}"
            screen.blit(hdr_font.render(p_lbl, True, COLOR_TEXT_DARK), (pill.x + 12, pill.y + 5))
            if lane.feedback_timer > 0.0 and lane.feedback_text:
                fb = hdr_font.render(lane.feedback_text, True, lane.feedback_color)
                screen.blit(fb, (pill.right - fb.get_width() - 12, pill.y + 5))

            for b in lane.balloons:
                sprite = self.assets.get_tinted_image("balloon.png", self._balloon_size, b.tint)
                r = b.rect
                screen.blit(sprite, r.topleft)
                lbl = ans_font.render(b.label, True, (255, 255, 255))
                screen.blit(lbl, lbl.get_rect(center=(r.centerx, r.y + int(r.height * 0.42))))
                badge_box = pygame.Rect(r.centerx - 12, r.bottom - 18, 24, 17)
                pygame.draw.rect(screen, (15, 23, 42), badge_box, border_radius=5)
                bs = badge_font.render(b.key_badge, True, COLOR_TEXT_LIGHT)
                screen.blit(bs, bs.get_rect(center=badge_box.center))

            q_rect = pygame.Rect(x_base, 486, 376, 94)
            draw_rounded_card(screen, q_rect, (255, 255, 255, 242), COLOR_PRIMARY, radius=12)
            prompt_surf = _render_fitted_formula(self.assets, lane.question_prompt, q_rect.width - 28, 18, COLOR_TEXT_DARK)
            screen.blit(prompt_surf, prompt_surf.get_rect(center=(q_rect.centerx, q_rect.y + 34)))
            keys_str = "按键: A / S / D / F" if side == 0 else "按键: J / K / L / ;"
            hint_surf = self.assets.get_font(13).render(keys_str, True, COLOR_TEXT_MUTED)
            screen.blit(hint_surf, hint_surf.get_rect(center=(q_rect.centerx, q_rect.bottom - 20)))

        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"P1 {self.lanes[0].score} : {self.lanes[1].score} P2",
            extra_text=f"倒计时: {int(self.time_left + 0.99)}s",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

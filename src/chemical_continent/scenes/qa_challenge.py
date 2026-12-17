"""Level 5 (1P) & Level 2 (2P): True/False Chemistry Q&A challenges (化学大挑战)."""

import random
from dataclasses import dataclass, field

import pygame

from chemical_continent.config import (
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_MUTED,
    SCENE_BALANCE_2P,
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCENE_QA_1P,
    SCENE_QA_2P,
    SCENE_REACTION_MAZE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, wrap_text
from chemical_continent.engine import Scene
from chemical_continent.ui import ResultOverlay, TopBar, draw_rounded_card


@dataclass
class _QAPlayerState:
    questions: list[dict] = field(default_factory=list)
    index: int = 0
    correct_count: int = 0
    wrong_count: int = 0
    feedback_timer: float = 0.0
    last_correct: bool | None = None
    last_explanation: str = ""
    finished: bool = False

    @property
    def current_question(self) -> dict | None:
        if 0 <= self.index < len(self.questions):
            return self.questions[self.index]
        return None


class QAOnePlayerScene(Scene):
    """单人第 5 关：化学大挑战（12 题限时判断对错 + 错题解析，完全由 dt 驱动）。"""

    QUESTION_COUNT = 12
    ROUND_DURATION = 90.0
    FEEDBACK_PAUSE = 1.25

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_QA_1P)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("第 5 关 · 化学大挑战")
        self.player = _QAPlayerState()
        self.time_left = self.ROUND_DURATION
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self.btn_true_rect = pygame.Rect(245, 476, 80, 80)
        self.btn_false_rect = pygame.Rect(475, 476, 80, 80)

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        all_questions: list[dict] = list(self.assets.load_json("qa_questions.json"))
        picked = random.sample(all_questions, min(self.QUESTION_COUNT, len(all_questions)))
        self.player = _QAPlayerState(questions=picked)
        self.time_left = self.ROUND_DURATION
        self.finished = False
        self.overlay = None

    def submit_answer(self, choice: bool) -> bool | None:
        """提交对/错选择；处于展示反馈或已结束时返回 None。"""
        if self.finished or self.player.finished or self.player.feedback_timer > 0.0:
            return None
        q = self.player.current_question
        if q is None:
            return None

        is_right = bool(q["answer"]) == choice
        if is_right:
            self.player.correct_count += 1
        else:
            self.player.wrong_count += 1

        self.player.last_correct = is_right
        self.player.last_explanation = q.get("explanation", "")
        self.player.feedback_timer = self.FEEDBACK_PAUSE
        return is_right

    def _finish(self) -> None:
        self.finished = True
        total = max(1, len(self.player.questions))
        accuracy = self.player.correct_count / total
        score = self.player.correct_count * 10
        stars = 3 if accuracy >= 0.9 else (2 if accuracy >= 0.65 else 1)
        self.state.record_result(SCENE_QA_1P, score, stars, True)
        self.overlay = ResultOverlay(
            title="化学大挑战完成！",
            subtitle=f"答对 {self.player.correct_count}/{total} 题，正确率 {int(accuracy * 100)}%",
            score_line=f"最终得分：{score} 分",
            success=True,
            stars=stars,
            next_scene=SCENE_REACTION_MAZE,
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
                    return SCENE_QA_1P
                if action == "next":
                    return SCENE_REACTION_MAZE
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return SCENE_LEVEL_SELECT_1P
                if event.key in (pygame.K_a, pygame.K_LEFT, pygame.K_y):
                    self.submit_answer(True)
                elif event.key in (pygame.K_d, pygame.K_RIGHT, pygame.K_n):
                    self.submit_answer(False)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.btn_true_rect.collidepoint(event.pos):
                    self.submit_answer(True)
                elif self.btn_false_rect.collidepoint(event.pos):
                    self.submit_answer(False)
        return None

    def update(self, dt: float) -> str | None:
        if self.finished:
            return None

        self.time_left = max(0.0, self.time_left - dt)
        if self.player.feedback_timer > 0.0:
            self.player.feedback_timer -= dt
            if self.player.feedback_timer <= 0.0:
                self.player.feedback_timer = 0.0
                self.player.index += 1
                if self.player.index >= len(self.player.questions):
                    self.player.finished = True
                    self._finish()
                    return None

        if self.time_left <= 0.0 and not self.finished:
            self._finish()
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_desert.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        card_rect = pygame.Rect(110, 96, 580, 324)
        draw_rounded_card(screen, card_rect, (255, 255, 255, 240), COLOR_PRIMARY, radius=18, border_width=2)

        q_num = min(self.player.index + 1, len(self.player.questions))
        hdr_font = self.assets.get_font(16, bold=True)
        hdr = hdr_font.render(f"第 {q_num} / {len(self.player.questions)} 题", True, COLOR_PRIMARY)
        screen.blit(hdr, (card_rect.x + 28, card_rect.y + 22))

        if self.player.feedback_timer > 0.0:
            icon_name = "good.png" if self.player.last_correct else "error.png"
            icon_size = (68, 90) if self.player.last_correct else (86, 86)
            icon_img = self.assets.get_image(icon_name, size=icon_size)
            screen.blit(icon_img, icon_img.get_rect(center=(card_rect.centerx, card_rect.y + 116)))

            status_txt = "回答正确！" if self.player.last_correct else "判断有误！"
            status_col = COLOR_SUCCESS if self.player.last_correct else COLOR_DANGER
            status_surf = self.assets.get_font(26, bold=True).render(status_txt, True, status_col)
            screen.blit(status_surf, status_surf.get_rect(center=(card_rect.centerx, card_rect.y + 184)))

            exp_font = self.assets.get_font(18)
            exp_lines = wrap_text(exp_font, self.player.last_explanation, card_rect.width - 64)
            ey = card_rect.y + 218
            for line in exp_lines[:3]:
                s = exp_font.render(line, True, COLOR_TEXT_MUTED)
                screen.blit(s, s.get_rect(center=(card_rect.centerx, ey)))
                ey += 28
        elif self.player.current_question is not None:
            q_font = self.assets.get_font(25, bold=True)
            lines = wrap_text(q_font, self.player.current_question["question"], card_rect.width - 72)
            total_h = len(lines) * 38
            ty = card_rect.centery - total_h // 2 + 8
            for line in lines:
                surf = q_font.render(line, True, COLOR_TEXT_DARK)
                screen.blit(surf, surf.get_rect(center=(card_rect.centerx, ty)))
                ty += 38

        # True / False buttons
        true_img = self.assets.get_image("button_pairs.png", size=(72, 72))
        false_img = self.assets.get_image("button_error.png", size=(72, 72))
        draw_rounded_card(screen, self.btn_true_rect, (220, 252, 231, 240), COLOR_SUCCESS, radius=16)
        screen.blit(true_img, true_img.get_rect(center=self.btn_true_rect.center))
        draw_rounded_card(screen, self.btn_false_rect, (254, 226, 226, 240), COLOR_DANGER, radius=16)
        screen.blit(false_img, false_img.get_rect(center=self.btn_false_rect.center))

        key_font = self.assets.get_font(15, bold=True)
        screen.blit(
            key_font.render("正确 [A / ←]", True, COLOR_TEXT_DARK),
            (self.btn_true_rect.x - 4, self.btn_true_rect.bottom + 6),
        )
        screen.blit(
            key_font.render("错误 [D / →]", True, COLOR_TEXT_DARK),
            (self.btn_false_rect.x - 4, self.btn_false_rect.bottom + 6),
        )

        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"答对: {self.player.correct_count}/{len(self.player.questions)}",
            extra_text=f"倒计时: {int(self.time_left + 0.99)}s",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)


class QATwoPlayerScene(Scene):
    """双人对战第 2 关：化学大挑战（各自独立题序 + 独立反馈 + A/D 与 ←/→ 操作）。"""

    QUESTION_COUNT = 8
    ROUND_DURATION = 75.0
    FEEDBACK_PAUSE = 1.1

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_QA_2P)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar("双人第 2 关 · 化学大挑战")
        self.players: list[_QAPlayerState] = [_QAPlayerState(), _QAPlayerState()]
        self.time_left = self.ROUND_DURATION
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self.btn_rects: tuple[tuple[pygame.Rect, pygame.Rect], tuple[pygame.Rect, pygame.Rect]] = (
            (pygame.Rect(68, 468, 76, 76), pygame.Rect(256, 468, 76, 76)),
            (pygame.Rect(468, 468, 76, 76), pygame.Rect(656, 468, 76, 76)),
        )

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        all_questions: list[dict] = list(self.assets.load_json("qa_questions.json"))
        count = min(self.QUESTION_COUNT, len(all_questions))
        self.players = [
            _QAPlayerState(questions=random.sample(all_questions, count)),
            _QAPlayerState(questions=random.sample(all_questions, count)),
        ]
        self.time_left = self.ROUND_DURATION
        self.finished = False
        self.overlay = None

    def submit_player_answer(self, side: int, choice: bool) -> bool | None:
        p = self.players[side]
        if self.finished or p.finished or p.feedback_timer > 0.0:
            return None
        q = p.current_question
        if q is None:
            return None
        is_right = bool(q["answer"]) == choice
        if is_right:
            p.correct_count += 1
        else:
            p.wrong_count += 1
        p.last_correct = is_right
        p.last_explanation = q.get("explanation", "")
        p.feedback_timer = self.FEEDBACK_PAUSE
        return is_right

    def _finish(self) -> None:
        self.finished = True
        p1, p2 = self.players[0].correct_count, self.players[1].correct_count
        best = max(p1, p2) * 10
        self.state.record_result(SCENE_QA_2P, best, 3 if max(p1, p2) >= 6 else 1, True)
        if p1 > p2:
            title = "玩家 1 获胜！"
        elif p2 > p1:
            title = "玩家 2 获胜！"
        else:
            title = "双人战平！"

        self.overlay = ResultOverlay(
            title=title,
            subtitle="双人化学知识对决结束！",
            score_line=f"玩家 1 答对 {p1} 题   VS   玩家 2 答对 {p2} 题",
            success=True,
            stars=0,
            next_scene=SCENE_BALANCE_2P,
            back_scene=SCENE_LEVEL_SELECT_2P,
            menu_scene=SCENE_MAIN_MENU,
        )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_2P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_QA_2P
                if action == "next":
                    return SCENE_BALANCE_2P
                if action == "back":
                    return SCENE_LEVEL_SELECT_2P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return SCENE_LEVEL_SELECT_2P
                if event.key == pygame.K_a:
                    self.submit_player_answer(0, True)
                elif event.key == pygame.K_d:
                    self.submit_player_answer(0, False)
                elif event.key == pygame.K_LEFT:
                    self.submit_player_answer(1, True)
                elif event.key == pygame.K_RIGHT:
                    self.submit_player_answer(1, False)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for side in (0, 1):
                    r_true, r_false = self.btn_rects[side]
                    if r_true.collidepoint(event.pos):
                        self.submit_player_answer(side, True)
                    elif r_false.collidepoint(event.pos):
                        self.submit_player_answer(side, False)
        return None

    def update(self, dt: float) -> str | None:
        if self.finished:
            return None

        self.time_left = max(0.0, self.time_left - dt)
        for p in self.players:
            if p.feedback_timer > 0.0:
                p.feedback_timer -= dt
                if p.feedback_timer <= 0.0:
                    p.feedback_timer = 0.0
                    p.index += 1
                    if p.index >= len(p.questions):
                        p.finished = True

        if all(p.finished for p in self.players) or self.time_left <= 0.0:
            self._finish()
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_desert_split.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))
        pygame.draw.line(screen, (30, 41, 59), (400, 56), (400, SCREEN_HEIGHT), 4)

        true_img = self.assets.get_image("button_pairs.png", size=(64, 64))
        false_img = self.assets.get_image("button_error.png", size=(64, 64))
        hdr_font = self.assets.get_font(16, bold=True)
        q_font = self.assets.get_font(20, bold=True)
        exp_font = self.assets.get_font(15)
        key_font = self.assets.get_font(14, bold=True)

        for side, p in enumerate(self.players):
            x_base = 24 if side == 0 else 424
            card = pygame.Rect(x_base, 86, 352, 344)
            draw_rounded_card(screen, card, (255, 255, 255, 240), COLOR_PRIMARY, radius=16)

            q_num = min(p.index + 1, len(p.questions))
            title_str = f"玩家 {side + 1} · 第 {q_num}/{len(p.questions)} 题 · 对 {p.correct_count}"
            screen.blit(hdr_font.render(title_str, True, COLOR_PRIMARY), (card.x + 18, card.y + 16))

            if p.finished:
                done_s = q_font.render("已全部作答，等待对手完成…", True, COLOR_SUCCESS)
                screen.blit(done_s, done_s.get_rect(center=card.center))
            elif p.feedback_timer > 0.0:
                icon_name = "good.png" if p.last_correct else "error.png"
                icon_size = (54, 72) if p.last_correct else (70, 70)
                icon = self.assets.get_image(icon_name, size=icon_size)
                screen.blit(icon, icon.get_rect(center=(card.centerx, card.y + 102)))
                st = "答对 +1" if p.last_correct else "答错了"
                col = COLOR_SUCCESS if p.last_correct else COLOR_DANGER
                screen.blit(q_font.render(st, True, col), q_font.render(st, True, col).get_rect(center=(card.centerx, card.y + 162)))
                lines = wrap_text(exp_font, p.last_explanation, card.width - 36)
                ey = card.y + 196
                for line in lines[:4]:
                    ls = exp_font.render(line, True, COLOR_TEXT_MUTED)
                    screen.blit(ls, ls.get_rect(center=(card.centerx, ey)))
                    ey += 24
            elif p.current_question is not None:
                lines = wrap_text(q_font, p.current_question["question"], card.width - 42)
                ty = card.centery - (len(lines) * 32) // 2 + 10
                for line in lines:
                    ls = q_font.render(line, True, COLOR_TEXT_DARK)
                    screen.blit(ls, ls.get_rect(center=(card.centerx, ty)))
                    ty += 32

            r_true, r_false = self.btn_rects[side]
            draw_rounded_card(screen, r_true, (220, 252, 231, 240), COLOR_SUCCESS, radius=14)
            screen.blit(true_img, true_img.get_rect(center=r_true.center))
            draw_rounded_card(screen, r_false, (254, 226, 226, 240), COLOR_DANGER, radius=14)
            screen.blit(false_img, false_img.get_rect(center=r_false.center))

            t_lbl = "对 [A]" if side == 0 else "对 [←]"
            f_lbl = "错 [D]" if side == 0 else "错 [→]"
            screen.blit(key_font.render(t_lbl, True, COLOR_TEXT_DARK), (r_true.x + 12, r_true.bottom + 6))
            screen.blit(key_font.render(f_lbl, True, COLOR_TEXT_DARK), (r_false.x + 12, r_false.bottom + 6))

        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"P1 {self.players[0].correct_count} : {self.players[1].correct_count} P2",
            extra_text=f"倒计时: {int(self.time_left + 0.99)}s",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

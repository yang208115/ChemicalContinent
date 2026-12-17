"""Level 9 (1P) & Level 4 (2P): Turn-based chemical reaction card battle (元素之战 · 反应卡牌对决)."""

import random
from dataclasses import dataclass

import pygame

from chemical_continent.config import (
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_PURPLE,
    COLOR_SUCCESS,
    COLOR_TEAL,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_TEXT_MUTED,
    SCENE_ELEMENT_BATTLE_1P,
    SCENE_ELEMENT_BATTLE_2P,
    SCENE_LEVEL_SELECT_1P,
    SCENE_LEVEL_SELECT_2P,
    SCENE_MAIN_MENU,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from chemical_continent.core import AssetManager, GameState, render_formula, wrap_text
from chemical_continent.engine import Scene
from chemical_continent.ui import (
    ParticleSystem,
    ResultOverlay,
    TopBar,
    UIButton,
    draw_rounded_card,
)

_ACTIVITY_SERIES = "金属活动性顺序: K  Ca  Na  Mg  Al  Zn  Fe  Sn  Pb  (H)  Cu  Hg  Ag  Pt  Au"


@dataclass
class _HandCard:
    data: dict
    rect: pygame.Rect
    key_index: int


def _build_interleaved_scenarios(all_scenarios: list[dict], count: int) -> list[dict]:
    """生成攻防交替的卡牌对决题列，保证单局同时练到“反应进攻”与“不反应防守”。"""
    attacks = [s for s in all_scenarios if s["mode"] == "attack"]
    defenses = [s for s in all_scenarios if s["mode"] == "defense"]
    random.shuffle(attacks)
    random.shuffle(defenses)

    result: list[dict] = []
    ai, di = 0, 0
    for turn in range(count):
        if turn % 2 == 0 and ai < len(attacks):
            result.append(attacks[ai])
            ai += 1
        elif di < len(defenses):
            result.append(defenses[di])
            di += 1
        elif ai < len(attacks):
            result.append(attacks[ai])
            ai += 1
    return result


def _render_fitted_formula(
    assets: AssetManager,
    formula: str,
    max_w: int,
    base_size: int,
    color: tuple[int, int, int],
) -> pygame.Surface:
    size = base_size
    surf = render_formula(assets, formula, size, color, bold=True)
    while surf.get_width() > max_w and size > 12:
        size -= 2
        surf = render_formula(assets, formula, size, color, bold=True)
    return surf


class _BaseBattleScene(Scene):
    """单/双人卡牌对决共用的舞台渲染与手牌布局逻辑。"""

    def __init__(self, scene_name: str, assets: AssetManager, state: GameState, title: str) -> None:
        super().__init__(scene_name)
        self.assets = assets
        self.state = state
        self.top_bar = TopBar(title)
        self.particles = ParticleSystem()
        self.scenarios: list[dict] = []
        self.round_idx = 0
        self.hand_cards: list[_HandCard] = []
        self.played_card: dict | None = None
        self.played_idx: int | None = None
        self.round_resolved = False
        self.finished = False
        self.overlay: ResultOverlay | None = None
        self.btn_next = UIButton(
            pygame.Rect(584, 250, 166, 40),
            "下一回合 [SPACE] →",
            bg_color=COLOR_SUCCESS,
            font_size=15,
        )

    def _load_round_cards(self) -> None:
        scenario = self.scenarios[self.round_idx]
        cards = list(scenario["cards"])
        random.shuffle(cards)

        card_w, card_h = 170, 152
        gap = 14
        start_x = (SCREEN_WIDTH - (4 * card_w + 3 * gap)) // 2
        y = 354
        self.hand_cards = [
            _HandCard(
                data=card,
                rect=pygame.Rect(start_x + idx * (card_w + gap), y, card_w, card_h),
                key_index=idx,
            )
            for idx, card in enumerate(cards)
        ]
        self.played_card = None
        self.played_idx = None
        self.round_resolved = False

    def _render_arena_core(
        self,
        screen: pygame.Surface,
        left_label: str,
        left_color: tuple[int, int, int],
    ) -> None:
        scenario = self.scenarios[self.round_idx]
        is_attack = scenario["mode"] == "attack"
        mode_col = COLOR_DANGER if is_attack else COLOR_TEAL
        mode_title = "【进攻】选出能发生反应的牌" if is_attack else "【防守】选出不反应的护盾牌"

        arena_rect = pygame.Rect(28, 108, SCREEN_WIDTH - 56, 196)
        draw_rounded_card(screen, arena_rect, (255, 255, 255, 238), mode_col, radius=16, border_width=2)

        badge_rect = pygame.Rect(arena_rect.x + 16, arena_rect.y + 12, 326, 28)
        pygame.draw.rect(screen, mode_col, badge_rect, border_radius=14)
        b_surf = self.assets.get_font(14, bold=True).render(mode_title, True, COLOR_TEXT_LIGHT)
        screen.blit(b_surf, b_surf.get_rect(center=badge_rect.center))

        # Enemy reagent card on right side (when resolved, shrink/keep tidy on left-right)
        enemy = scenario["enemy"]
        if not self.round_resolved:
            # Show Ally slot on left & Enemy card on right
            ally_box = pygame.Rect(arena_rect.x + 48, arena_rect.y + 52, 220, 126)
            draw_rounded_card(screen, ally_box, (239, 246, 255), left_color, radius=14, border_width=2, shadow=False)
            al_surf = self.assets.get_font(16, bold=True).render(left_label, True, left_color)
            screen.blit(al_surf, al_surf.get_rect(center=(ally_box.centerx, ally_box.y + 28)))
            hint_surf = self.assets.get_font(15).render("请从下方选择卡牌出战", True, COLOR_TEXT_MUTED)
            screen.blit(hint_surf, hint_surf.get_rect(center=(ally_box.centerx, ally_box.y + 78)))

            vs_surf = self.assets.get_font(28, bold=True).render("VS", True, mode_col)
            screen.blit(vs_surf, vs_surf.get_rect(center=(arena_rect.centerx, arena_rect.y + 114)))

            enemy_box = pygame.Rect(arena_rect.right - 268, arena_rect.y + 52, 220, 126)
            draw_rounded_card(screen, enemy_box, (254, 242, 242), COLOR_DANGER, radius=14, border_width=2, shadow=False)
            tag_surf = self.assets.get_font(13, bold=True).render(f"敌方试剂 · {enemy['tag']}", True, COLOR_DANGER)
            screen.blit(tag_surf, tag_surf.get_rect(center=(enemy_box.centerx, enemy_box.y + 20)))
            ef_surf = _render_fitted_formula(self.assets, enemy["formula"], enemy_box.width - 24, 30, COLOR_TEXT_DARK)
            screen.blit(ef_surf, ef_surf.get_rect(center=(enemy_box.centerx, enemy_box.y + 66)))
            en_surf = self.assets.get_font(16, bold=True).render(enemy["name"], True, COLOR_TEXT_MUTED)
            screen.blit(en_surf, en_surf.get_rect(center=(enemy_box.centerx, enemy_box.bottom - 20)))
        else:
            assert self.played_card is not None
            ok = bool(self.played_card["correct"])
            res_col = COLOR_SUCCESS if ok else COLOR_DANGER
            res_title = "出牌成功！" if ok else "出牌失误！"

            pill = pygame.Rect(arena_rect.right - 140, arena_rect.y + 12, 124, 28)
            pygame.draw.rect(screen, res_col, pill, border_radius=14)
            rs = self.assets.get_font(14, bold=True).render(res_title, True, COLOR_TEXT_LIGHT)
            screen.blit(rs, rs.get_rect(center=pill.center))

            eq_text = self.played_card["equation"] or f"{self.played_card['formula']} + {enemy['formula']} → 无明显反应"
            eq_surf = _render_fitted_formula(self.assets, eq_text, arena_rect.width - 48, 22, res_col)
            screen.blit(eq_surf, (arena_rect.x + 24, arena_rect.y + 52))

            reason_font = self.assets.get_font(16)
            max_rw = self.btn_next.rect.left - arena_rect.x - 38
            reason_lines = wrap_text(reason_font, f"原理解析：{self.played_card['reason']}", max_rw)
            ry = arena_rect.y + 96
            for line in reason_lines[:4]:
                screen.blit(reason_font.render(line, True, COLOR_TEXT_DARK), (arena_rect.x + 24, ry))
                ry += 25

            self.btn_next.render(screen, self.assets)

        # Metal activity reference strip
        ref_rect = pygame.Rect(28, 312, SCREEN_WIDTH - 56, 32)
        draw_rounded_card(screen, ref_rect, (15, 23, 42, 210), (147, 197, 253), radius=10, border_width=1, shadow=False)
        ref_surf = self.assets.get_font(14, bold=True).render(_ACTIVITY_SERIES, True, COLOR_TEXT_LIGHT)
        screen.blit(ref_surf, ref_surf.get_rect(center=ref_rect.center))

        # Hand cards
        mouse_pos = pygame.mouse.get_pos()
        tag_font = self.assets.get_font(13, bold=True)
        name_font = self.assets.get_font(16, bold=True)
        key_font = self.assets.get_font(13, bold=True)

        for card in self.hand_cards:
            r = card.rect
            hovered = not self.round_resolved and r.collidepoint(mouse_pos)
            is_chosen = self.played_idx == card.key_index
            is_right_ans = bool(card.data["correct"])

            if self.round_resolved:
                if is_right_ans:
                    border, fill = COLOR_SUCCESS, (240, 253, 244)
                elif is_chosen:
                    border, fill = COLOR_DANGER, (254, 242, 242)
                else:
                    border, fill = (203, 213, 225), (241, 245, 249)
            else:
                border = COLOR_PRIMARY if hovered else (148, 163, 184)
                fill = (239, 246, 255) if hovered else (255, 255, 255)

            draw_r = r.move(0, -4) if hovered else r
            draw_rounded_card(screen, draw_r, fill, border, radius=14, border_width=3 if (hovered or is_chosen or (self.round_resolved and is_right_ans)) else 2)

            ribbon = pygame.Rect(draw_r.x, draw_r.y, draw_r.width, 28)
            ribbon_col = COLOR_SUCCESS if (self.round_resolved and is_right_ans) else (COLOR_DANGER if (self.round_resolved and is_chosen) else COLOR_PURPLE)
            pygame.draw.rect(screen, ribbon_col, ribbon, border_top_left_radius=12, border_top_right_radius=12)
            t_surf = tag_font.render(card.data["tag"], True, COLOR_TEXT_LIGHT)
            screen.blit(t_surf, t_surf.get_rect(center=ribbon.center))

            f_surf = _render_fitted_formula(self.assets, card.data["formula"], draw_r.width - 20, 26, COLOR_TEXT_DARK)
            screen.blit(f_surf, f_surf.get_rect(center=(draw_r.centerx, draw_r.y + 72)))

            n_surf = name_font.render(card.data["name"], True, COLOR_TEXT_MUTED)
            screen.blit(n_surf, n_surf.get_rect(center=(draw_r.centerx, draw_r.bottom - 38)))

            k_box = pygame.Rect(draw_r.centerx - 24, draw_r.bottom - 24, 48, 18)
            pygame.draw.rect(screen, (30, 41, 59), k_box, border_radius=6)
            ks = key_font.render(f"按 {card.key_index + 1}", True, COLOR_TEXT_LIGHT)
            screen.blit(ks, ks.get_rect(center=k_box.center))

        # Bottom prompt bar
        p_rect = pygame.Rect(28, 520, SCREEN_WIDTH - 56, 62)
        draw_rounded_card(screen, p_rect, (255, 255, 255, 236), (147, 197, 253), radius=14)
        p_font = self.assets.get_font(16, bold=True)
        p_surf = p_font.render(scenario["prompt"], True, COLOR_TEXT_DARK)
        screen.blit(p_surf, p_surf.get_rect(center=(p_rect.centerx, p_rect.y + 21)))
        sub_h = self.assets.get_font(13).render(
            "操作提示：鼠标点击卡牌，或按键盘 [1] [2] [3] [4] 出牌；出牌后按 [SPACE] 进入下一回合",
            True,
            COLOR_TEXT_MUTED,
        )
        screen.blit(sub_h, sub_h.get_rect(center=(p_rect.centerx, p_rect.bottom - 16)))


class ElementBattleOnePlayerScene(_BaseBattleScene):
    """单人第 9 关：元素之战 · 反应卡牌对决（非金属/稀有气体联军 vs 金属军团）。"""

    MAX_PLAYER_HP = 3
    MAX_ENEMY_HP = 4
    MAX_ROUNDS = 8

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_ELEMENT_BATTLE_1P, assets, state, "第 9 关 · 元素之战")
        self.player_hp = self.MAX_PLAYER_HP
        self.enemy_hp = self.MAX_ENEMY_HP
        self.score = 0

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.particles.clear()
        all_scenarios: list[dict] = list(self.assets.load_json("reaction_cards.json"))
        self.scenarios = _build_interleaved_scenarios(all_scenarios, self.MAX_ROUNDS)
        self.round_idx = 0
        self.player_hp = self.MAX_PLAYER_HP
        self.enemy_hp = self.MAX_ENEMY_HP
        self.score = 0
        self.finished = False
        self.overlay = None
        self._load_round_cards()

    def play_card(self, card_idx: int) -> bool:
        """打出第 card_idx 张卡牌并即时结算反应与血量变化。"""
        if self.finished or self.round_resolved or not (0 <= card_idx < len(self.hand_cards)):
            return False

        card = self.hand_cards[card_idx]
        self.played_card = card.data
        self.played_idx = card_idx
        self.round_resolved = True

        ok = bool(card.data["correct"])
        if ok:
            self.enemy_hp = max(0, self.enemy_hp - 1)
            self.score += 15
            self.particles.emit_burst(card.rect.center, COLOR_SUCCESS, count=20)
        else:
            self.player_hp = max(0, self.player_hp - 1)
            self.particles.emit_burst(card.rect.center, COLOR_DANGER, count=16)

        self.btn_next.text = (
            "查看战果 [SPACE] →"
            if (self.enemy_hp <= 0 or self.player_hp <= 0 or self.round_idx + 1 >= len(self.scenarios))
            else "下一回合 [SPACE] →"
        )
        return ok

    def advance_turn(self) -> None:
        if not self.round_resolved or self.finished:
            return
        if self.enemy_hp <= 0:
            self._finish(True)
        elif self.player_hp <= 0:
            self._finish(False)
        elif self.round_idx + 1 < len(self.scenarios):
            self.round_idx += 1
            self._load_round_cards()
        else:
            self._finish(self.player_hp >= self.enemy_hp)

    def _finish(self, cleared: bool) -> None:
        self.finished = True
        stars = (3 if self.player_hp == self.MAX_PLAYER_HP else (2 if self.player_hp == 2 else 1)) if cleared else 0
        final_score = self.score + (self.player_hp * 10 if cleared else 0)
        self.state.record_result(SCENE_ELEMENT_BATTLE_1P, final_score, stars, cleared)
        if cleared:
            self.overlay = ResultOverlay(
                title="元素联军凯旋而归！",
                subtitle=f"成功击退金属军团，保卫了化学大陆！剩余生命 {self.player_hp}/{self.MAX_PLAYER_HP}",
                score_line=f"最终战绩：{final_score} 分",
                success=True,
                stars=stars,
                next_scene=None,
                back_scene=SCENE_LEVEL_SELECT_1P,
                menu_scene=SCENE_MAIN_MENU,
            )
        else:
            self.overlay = ResultOverlay(
                title="防线被突破，重整再战！",
                subtitle="参考金属活动性顺序与复分解条件，再来挑战一次吧！",
                score_line=f"本局得分：{self.score} 分",
                success=False,
                stars=0,
                next_scene=None,
                back_scene=SCENE_LEVEL_SELECT_1P,
                menu_scene=SCENE_MAIN_MENU,
            )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        key_map = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_1P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_ELEMENT_BATTLE_1P
                if action == "back":
                    return SCENE_LEVEL_SELECT_1P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_1P

            if self.round_resolved:
                if self.btn_next.handle_event(event) or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)
                ):
                    self.advance_turn()
                continue

            if event.type == pygame.KEYDOWN and event.key in key_map:
                self.play_card(key_map[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for card in self.hand_cards:
                    if card.rect.collidepoint(event.pos):
                        self.play_card(card.key_index)
                        break
        return None

    def update(self, dt: float) -> str | None:
        self.particles.update(dt)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        # Status HP bar
        hp_font = self.assets.get_font(16, bold=True)
        p_box = pygame.Rect(28, 64, 340, 36)
        e_box = pygame.Rect(SCREEN_WIDTH - 28 - 340, 64, 340, 36)
        draw_rounded_card(screen, p_box, (255, 255, 255, 236), COLOR_PRIMARY, radius=10, shadow=False)
        draw_rounded_card(screen, e_box, (255, 255, 255, 236), COLOR_DANGER, radius=10, shadow=False)

        p_hearts = "♥ " * self.player_hp + "♡ " * (self.MAX_PLAYER_HP - self.player_hp)
        e_hearts = "♦ " * self.enemy_hp + "♢ " * (self.MAX_ENEMY_HP - self.enemy_hp)
        screen.blit(hp_font.render(f"主角联军生命: {p_hearts.strip()}", True, COLOR_PRIMARY), (p_box.x + 14, p_box.y + 7))
        screen.blit(hp_font.render(f"敌军防线血量: {e_hearts.strip()}", True, COLOR_DANGER), (e_box.x + 14, e_box.y + 7))

        self._render_arena_core(screen, "碳战士小队", COLOR_PRIMARY)
        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"得分: {self.score}",
            extra_text=f"第 {self.round_idx + 1}/{len(self.scenarios)} 回合",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)


class ElementBattleTwoPlayerScene(_BaseBattleScene):
    """双人对战第 4 关：元素之战 · 课堂 PK（红蓝两队轮流上台攻防出牌，共 8 轮）。"""

    TOTAL_ROUNDS = 8

    def __init__(self, assets: AssetManager, state: GameState) -> None:
        super().__init__(SCENE_ELEMENT_BATTLE_2P, assets, state, "双人第 4 关 · 元素之战 PK")
        self.team_scores = [0, 0]

    def on_enter(self, screen: pygame.Surface) -> None:
        self.assets.play_bgm()
        self.particles.clear()
        all_scenarios: list[dict] = list(self.assets.load_json("reaction_cards.json"))
        self.scenarios = _build_interleaved_scenarios(all_scenarios, self.TOTAL_ROUNDS)
        self.round_idx = 0
        self.team_scores = [0, 0]
        self.finished = False
        self.overlay = None
        self._load_round_cards()

    @property
    def active_team(self) -> int:
        return self.round_idx % 2  # 0 = 红队(P1), 1 = 蓝队(P2)

    def play_card(self, card_idx: int) -> bool:
        if self.finished or self.round_resolved or not (0 <= card_idx < len(self.hand_cards)):
            return False

        card = self.hand_cards[card_idx]
        self.played_card = card.data
        self.played_idx = card_idx
        self.round_resolved = True

        ok = bool(card.data["correct"])
        if ok:
            self.team_scores[self.active_team] += 1
            self.particles.emit_burst(card.rect.center, COLOR_SUCCESS, count=20)
        else:
            self.particles.emit_burst(card.rect.center, COLOR_DANGER, count=16)

        self.btn_next.text = (
            "查看总分 [SPACE] →" if self.round_idx + 1 >= len(self.scenarios) else "下一回合 [SPACE] →"
        )
        return ok

    def advance_turn(self) -> None:
        if not self.round_resolved or self.finished:
            return
        if self.round_idx + 1 < len(self.scenarios):
            self.round_idx += 1
            self._load_round_cards()
        else:
            self._finish()

    def _finish(self) -> None:
        self.finished = True
        r_score, b_score = self.team_scores
        self.state.record_result(SCENE_ELEMENT_BATTLE_2P, max(r_score, b_score) * 10, 3 if max(r_score, b_score) >= 3 else 1, True)
        if r_score > b_score:
            title = "红队（玩家 1）获胜！"
        elif b_score > r_score:
            title = "蓝队（玩家 2）获胜！"
        else:
            title = "红蓝两队平分秋色！"

        self.overlay = ResultOverlay(
            title=title,
            subtitle="8 轮化学反应卡牌课堂对抗结束！",
            score_line=f"红队: {r_score} 分   VS   蓝队: {b_score} 分",
            success=True,
            stars=0,
            next_scene=None,
            back_scene=SCENE_LEVEL_SELECT_2P,
            menu_scene=SCENE_MAIN_MENU,
        )

    def handle_events(self, events: list[pygame.event.Event]) -> str | None:
        key_map = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}
        for event in events:
            if self.top_bar.handle_event(event, self.assets) == "back":
                return SCENE_LEVEL_SELECT_2P

            if self.overlay is not None:
                action = self.overlay.handle_event(event)
                if action == "retry":
                    return SCENE_ELEMENT_BATTLE_2P
                if action == "back":
                    return SCENE_LEVEL_SELECT_2P
                if action == "menu":
                    return SCENE_MAIN_MENU
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return SCENE_LEVEL_SELECT_2P

            if self.round_resolved:
                if self.btn_next.handle_event(event) or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)
                ):
                    self.advance_turn()
                continue

            if event.type == pygame.KEYDOWN and event.key in key_map:
                self.play_card(key_map[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for card in self.hand_cards:
                    if card.rect.collidepoint(event.pos):
                        self.play_card(card.key_index)
                        break
        return None

    def update(self, dt: float) -> str | None:
        self.particles.update(dt)
        return None

    def render(self, screen: pygame.Surface) -> None:
        bg = self.assets.get_image("bg_skies.png", size=(SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
        screen.blit(bg, (0, 0))

        team_font = self.assets.get_font(16, bold=True)
        red_box = pygame.Rect(28, 64, 210, 36)
        turn_box = pygame.Rect(256, 64, 288, 36)
        blue_box = pygame.Rect(SCREEN_WIDTH - 28 - 210, 64, 210, 36)

        red_active = self.active_team == 0
        draw_rounded_card(
            screen,
            red_box,
            (254, 226, 226) if red_active else (255, 255, 255, 230),
            COLOR_DANGER,
            radius=10,
            border_width=3 if red_active else 1,
            shadow=False,
        )
        draw_rounded_card(
            screen,
            blue_box,
            (219, 234, 254) if not red_active else (255, 255, 255, 230),
            COLOR_PRIMARY,
            radius=10,
            border_width=3 if not red_active else 1,
            shadow=False,
        )
        turn_col = COLOR_DANGER if red_active else COLOR_PRIMARY
        draw_rounded_card(screen, turn_box, turn_col, turn_col, radius=18, border_width=0, shadow=False)

        r_txt = team_font.render(f"红队 (玩家 1): {self.team_scores[0]} 分", True, COLOR_DANGER)
        b_txt = team_font.render(f"蓝队 (玩家 2): {self.team_scores[1]} 分", True, COLOR_PRIMARY)
        t_txt = team_font.render("当前出牌：红队 (P1)" if red_active else "当前出牌：蓝队 (P2)", True, COLOR_TEXT_LIGHT)
        screen.blit(r_txt, r_txt.get_rect(center=red_box.center))
        screen.blit(b_txt, b_txt.get_rect(center=blue_box.center))
        screen.blit(t_txt, t_txt.get_rect(center=turn_box.center))

        ally_name = "红队 · 出战位" if red_active else "蓝队 · 出战位"
        self._render_arena_core(screen, ally_name, turn_col)
        self.particles.render(screen)
        self.top_bar.render(
            screen,
            self.assets,
            score_text=f"红 {self.team_scores[0]} : {self.team_scores[1]} 蓝",
            extra_text=f"第 {self.round_idx + 1}/{len(self.scenarios)} 回合",
        )
        if self.overlay is not None:
            self.overlay.render(screen, self.assets)

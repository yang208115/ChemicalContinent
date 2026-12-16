"""Session progress and best score tracking across scenes."""

from dataclasses import dataclass, field


@dataclass
class GameState:
    """跨场景共享的会话状态（记录通关情况、最佳得分与星级）。"""

    best_scores: dict[str, int] = field(default_factory=dict)
    level_stars: dict[str, int] = field(default_factory=dict)
    completed_levels: set[str] = field(default_factory=set)
    prologue_seen: bool = False

    def record_result(self, level_id: str, score: int, stars: int, cleared: bool) -> None:
        """更新指定关卡的历史最高分、最高星级与通关状态。"""
        prev_score = self.best_scores.get(level_id, 0)
        self.best_scores[level_id] = max(prev_score, score)
        clamped_stars = max(0, min(3, stars))
        self.level_stars[level_id] = max(self.level_stars.get(level_id, 0), clamped_stars)
        if cleared:
            self.completed_levels.add(level_id)

    def total_stars(self, level_ids: list[str]) -> int:
        """计算指定关卡列表的累计星数。"""
        return sum(self.level_stars.get(level_id, 0) for level_id in level_ids)

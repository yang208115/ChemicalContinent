"""Lightweight particle burst effects updated cleanly via dt."""

import math
import random
from dataclasses import dataclass

import pygame


@dataclass
class _Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    radius: float
    color: tuple[int, int, int]


class ParticleSystem:
    """轻量级粒子特效系统，用于气球爆裂、吸附与过关庆祝。"""

    def __init__(self) -> None:
        self._particles: list[_Particle] = []

    def clear(self) -> None:
        self._particles.clear()

    def emit_burst(
        self,
        pos: tuple[float, float],
        color: tuple[int, int, int],
        count: int = 16,
        speed: float = 150.0,
    ) -> None:
        for i in range(count):
            angle = (math.tau * i / count) + random.uniform(-0.25, 0.25)
            vel = random.uniform(speed * 0.45, speed * 1.15)
            life = random.uniform(0.32, 0.65)
            self._particles.append(
                _Particle(
                    x=float(pos[0]),
                    y=float(pos[1]),
                    vx=math.cos(angle) * vel,
                    vy=math.sin(angle) * vel - 30.0,
                    life=life,
                    max_life=life,
                    radius=random.uniform(3.0, 6.0),
                    color=color,
                )
            )

    def update(self, dt: float) -> None:
        alive: list[_Particle] = []
        for p in self._particles:
            p.life -= dt
            if p.life > 0.0:
                p.vy += 280.0 * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive.append(p)
        self._particles = alive

    def render(self, screen: pygame.Surface) -> None:
        for p in self._particles:
            ratio = max(0.0, p.life / p.max_life)
            radius = max(1, int(p.radius * ratio))
            pygame.draw.circle(screen, p.color, (int(p.x), int(p.y)), radius)

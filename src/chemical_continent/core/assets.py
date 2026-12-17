"""Cached asset loading, cross-platform CJK font discovery, and safe audio controls."""

import json
from pathlib import Path
from typing import Any

import pygame

from chemical_continent.config import AUDIO_DIR, DATA_DIR, IMAGES_DIR

_FONT_CANDIDATE_PATHS = (
    # Linux CJK fonts
    "/usr/share/fonts/adobe-source-han-sans/SourceHanSansCN-Regular.otf",
    "/usr/share/fonts/adobe-source-han-sans/SourceHanSansCN-Medium.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    # Windows CJK fonts
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    # macOS CJK fonts
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
)

_FONT_CANDIDATE_NAMES = (
    "sourcehansanscn,notosanscjksc,notosansmonoCJKsc,microsoftyahei,simhei,simsun,pingfangsc,wqyzenhei"
)


class AssetManager:
    """集中管理图片、字体、音效与 JSON 题库缓存，避免每帧重复读盘。"""

    def __init__(self) -> None:
        self._images: dict[tuple[str, tuple[int, int] | None, bool], pygame.Surface] = {}
        self._tinted_images: dict[tuple[str, tuple[int, int] | None, tuple[int, int, int]], pygame.Surface] = {}
        self._fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self._json_cache: dict[str, Any] = {}
        self._font_path: str | None = self._discover_font_path()
        self.audio_available = False
        self.is_muted = False
        self._bgm_loaded = False

    def _discover_font_path(self) -> str | None:
        for raw_path in _FONT_CANDIDATE_PATHS:
            path = Path(raw_path)
            if path.is_file():
                return str(path)
        matched = pygame.font.match_font(_FONT_CANDIDATE_NAMES)
        if matched and Path(matched).is_file():
            return matched
        return None

    def get_font(self, size: int, bold: bool = False) -> pygame.font.Font:
        """获取带缓存的字体实例（支持中文且可模拟加粗）。"""
        key = (size, bold)
        if key not in self._fonts:
            if not pygame.font.get_init():
                pygame.font.init()
            font = (
                pygame.font.Font(self._font_path, size)
                if self._font_path is not None
                else pygame.font.Font(None, size)
            )
            if bold:
                font.set_bold(True)
            self._fonts[key] = font
        return self._fonts[key]

    def get_image(
        self,
        name: str,
        size: tuple[int, int] | None = None,
        alpha: bool = True,
    ) -> pygame.Surface:
        """加载并缓存图像，仅在显示表面已初始化时执行 convert 优化。"""
        key = (name, size, alpha)
        if key in self._images:
            return self._images[key]

        path = IMAGES_DIR / name
        surface = pygame.image.load(str(path))
        if pygame.display.get_surface() is not None:
            surface = surface.convert_alpha() if alpha else surface.convert()
        if size is not None and surface.get_size() != size:
            surface = pygame.transform.smoothscale(surface, size)

        self._images[key] = surface
        return surface

    def get_tinted_image(
        self,
        name: str,
        size: tuple[int, int] | None,
        tint: tuple[int, int, int],
    ) -> pygame.Surface:
        """保留白色高光并替换彩度主色调，生成缓存着色贴图（用于彩色气球等）。"""
        key = (name, size, tint)
        if key in self._tinted_images:
            return self._tinted_images[key]

        base = self.get_image(name, size=size, alpha=True)
        tr, tg, tb = tint
        raw = pygame.image.tobytes(base, "RGBA")
        out = bytearray(len(raw))
        for i in range(0, len(raw), 4):
            a = raw[i + 3]
            if a == 0:
                continue
            r, g, b = raw[i], raw[i + 1], raw[i + 2]
            hi = max(r, g, b)
            lo = min(r, g, b)
            sat = hi - lo
            out[i] = min(255, lo + (sat * tr) // 255)
            out[i + 1] = min(255, lo + (sat * tg) // 255)
            out[i + 2] = min(255, lo + (sat * tb) // 255)
            out[i + 3] = a

        recolored = pygame.image.frombytes(bytes(out), base.get_size(), "RGBA")
        if pygame.display.get_surface() is not None:
            recolored = recolored.convert_alpha()
        self._tinted_images[key] = recolored
        return recolored

    def load_json(self, name: str) -> Any:
        """从 assets/data 读取并缓存 UTF-8 JSON 数据。"""
        if name not in self._json_cache:
            path = DATA_DIR / name
            with path.open("r", encoding="utf-8") as f:
                self._json_cache[name] = json.load(f)
        return self._json_cache[name]

    def init_audio(self) -> None:
        """安全初始化 pygame.mixer（无音频设备时优雅降级为静音）。"""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.audio_available = True
        except pygame.error:
            self.audio_available = False

    def play_bgm(self, filename: str = "bgm.mp3", volume: float = 0.35) -> None:
        """循环播放背景音乐（若未静音且设备可用）。"""
        if not self.audio_available:
            self.init_audio()
        if not self.audio_available:
            return
        try:
            if not self._bgm_loaded:
                pygame.mixer.music.load(str(AUDIO_DIR / filename))
                self._bgm_loaded = True
            pygame.mixer.music.set_volume(0.0 if self.is_muted else volume)
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)
        except pygame.error:
            self.audio_available = False

    def stop_bgm(self) -> None:
        """停止背景音乐播放。"""
        if not self.audio_available:
            return
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    def toggle_mute(self) -> bool:
        """切换静音状态并返回当前是否静音。"""
        self.is_muted = not self.is_muted
        if self.audio_available:
            try:
                pygame.mixer.music.set_volume(0.0 if self.is_muted else 0.35)
            except pygame.error:
                pass
        return self.is_muted

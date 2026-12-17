"""Data integrity and scientific accuracy tests for chemistry JSON banks."""

import json
import sys
from pathlib import Path

import pygame

from chemical_continent.config import resolve_assets_dir
from chemical_continent.core import AssetManager, wrap_text

DATA_DIR = Path(__file__).resolve().parents[1] / "assets" / "data"


def test_qa_questions_integrity_and_scientific_fixes() -> None:
    with (DATA_DIR / "qa_questions.json").open("r", encoding="utf-8") as f:
        questions = json.load(f)

    assert len(questions) == 32
    seen_texts: set[str] = set()
    by_text: dict[str, dict] = {}
    for item in questions:
        assert isinstance(item["id"], int)
        assert isinstance(item["question"], str) and item["question"].strip()
        assert isinstance(item["answer"], bool)
        assert isinstance(item["explanation"], str) and len(item["explanation"].strip()) >= 8
        assert item["question"] not in seen_texts, f"Duplicate question: {item['question']}"
        seen_texts.add(item["question"])
        by_text[item["question"]] = item

    # Verify previously broken items from 2024 repo were corrected
    assert by_text["硫酸与氢氧化钠反应能够产生硫酸钠和水"]["answer"] is True
    assert by_text["铝在空气中容易被氧化"]["answer"] is True
    assert by_text["石膏是硫酸钙的水合物"]["answer"] is True
    assert by_text["硫酸铜溶液是绿色的"]["answer"] is False


def test_valence_questions_integrity() -> None:
    with (DATA_DIR / "valence_questions.json").open("r", encoding="utf-8") as f:
        payload = json.load(f)

    pool = payload["distractor_pool"]
    questions = payload["questions"]

    assert len(set(pool)) >= 8
    assert len(questions) >= 15

    prompts: set[str] = set()
    for q in questions:
        assert q["prompt"] not in prompts
        prompts.add(q["prompt"])
        assert q["answer"] in pool
        assert len([x for x in pool if x != q["answer"]]) >= 3
        assert q["explanation"].strip()


def test_wrap_text_never_orphans_cjk_punctuation() -> None:
    pygame.font.init()
    try:
        font = AssetManager().get_font(20)
        story = (
            "在“化学大陆”，金属元素与其他元素之间的矛盾愈演愈烈，演变成了一场激烈的元素之战。\n"
            "主角在做化学实验时意外睡着，醒来却发现自己身处陌生战场。\n"
            "危急时刻，金属小兵向他发起袭击，一位身着“碳 (C)”战袍的战士挺身而出救下了他。\n"
            "为了报答救命之恩，主角决定运用化学知识，帮助非金属与稀有气体元素平息这场元素争端……"
        )
        forbidden = set("。，、；：！？）》】”’….,;:!?)")
        for max_w in (480, 560, 608, 610):
            for para in story.splitlines():
                lines = wrap_text(font, para, max_w)
                assert lines
                for line in lines:
                    assert line
                    assert line[0] not in forbidden, f"Orphan punctuation line: {line!r}"
    finally:
        pygame.font.quit()


def test_resolve_assets_dir_handles_pyinstaller_meipass(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("PYINSTALLER_TEST_UNUSED", raising=False)
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    assert resolve_assets_dir() == DATA_DIR.parent

    bundled_assets = tmp_path / "assets"
    bundled_assets.mkdir()
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert resolve_assets_dir() == bundled_assets

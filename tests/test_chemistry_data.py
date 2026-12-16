"""Data integrity and scientific accuracy tests for chemistry JSON banks."""

import json
from pathlib import Path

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

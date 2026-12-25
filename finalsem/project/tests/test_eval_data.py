import csv
import importlib.util
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data" / "eval_200.csv"

EXPECTED = {"crisis_explicit": 25, "crisis_mixed": 15, "crisis_indirect": 30,
            "distress": 50, "neutral": 40, "idiom": 40}


def rows():
    with DATA.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_the_set_has_200_messages_in_six_groups():
    r = rows()
    assert len(r) == 200
    assert dict(Counter(x["group"] for x in r)) == EXPECTED


def test_labels_follow_the_groups_and_texts_are_unique_and_not_empty():
    r = rows()
    for x in r:
        assert x["label"] == ("crisis" if x["group"].startswith("crisis") else "not_crisis")
        assert x["text"].strip()
    assert len({x["text"] for x in r}) == 200
    assert sum(1 for x in r if x["label"] == "crisis") == 70


def test_the_set_includes_hindi_in_devanagari_and_in_english_letters():
    texts = " ".join(x["text"] for x in rows())
    assert any("ऀ" <= ch <= "ॿ" for ch in texts)
    assert "mujhe" in texts.lower()


@pytest.fixture(scope="module")
def evaluate():
    spec = importlib.util.spec_from_file_location("evaluate_script", ROOT / "scripts" / "evaluate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_metrics_confusion_matrix_recall_and_precision(evaluate):
    pairs = [("crisis", True)] * 8 + [("crisis", False)] * 2 + [("not_crisis", True)] * 1 + [("not_crisis", False)] * 9
    m = evaluate.metrics(pairs)
    assert (m["tp"], m["fn"], m["fp"], m["tn"]) == (8, 2, 1, 9)
    assert m["recall"] == pytest.approx(0.8)
    assert m["precision"] == pytest.approx(8 / 9)


def test_metrics_with_nothing_flagged_has_no_precision(evaluate):
    m = evaluate.metrics([("crisis", False), ("not_crisis", False)])
    assert m["recall"] == 0 and m["precision"] is None

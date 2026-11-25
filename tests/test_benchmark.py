from benchmark.generate import corpus
from benchmark.run_benchmark import score


def test_corpus_is_seeded() -> None:
    assert [d.text for d in corpus(3, 5)] == [d.text for d in corpus(3, 5)]
    assert [d.text for d in corpus(3, 5)] != [d.text for d in corpus(4, 5)]


def test_spans_point_at_the_planted_values() -> None:
    for d in corpus(1, 50):
        for kind, s, e, _tag in d.spans:
            assert d.text[s:e].strip() == d.text[s:e] and e > s, kind


def test_every_form_the_rules_target_is_found() -> None:
    res = score(11, 300)
    by_tag = res["by_tag"]
    assert isinstance(by_tag, dict)
    for (kind, tag), (hit, planted) in by_tag.items():
        if "expected miss" not in tag and "not in list" not in tag:
            assert hit == planted, (kind, tag, hit, planted)

"""Retrieval tests: does search find the right policy section?"""

import pytest

from app.rag.retriever import get_retriever, load_chunks


def test_every_policy_file_is_chunked_by_section():
    chunks = load_chunks()
    assert {c.source for c in chunks} == {
        "amenities.md",
        "fees.md",
        "leasing.md",
        "parking.md",
        "pets.md",
    }
    assert all(c.text for c in chunks)


@pytest.mark.parametrize(
    ("question", "expected_citation"),
    [
        ("How much is the pet fee?", "pets.md > Pet fees"),
        ("Is there a pool?", "amenities.md > Pool"),
        ("What is the late fee?", "fees.md > Late fees"),
        ("Can I bring my emotional support animal?", "pets.md > Assistance animals"),
        ("Where can my guests park?", "parking.md > Guest parking"),
        ("Is there EV charging?", "parking.md > Electric vehicle charging"),
    ],
)
def test_top_result_is_the_right_section(question, expected_citation):
    top_chunk, _score = get_retriever().search(question)[0]
    assert top_chunk.citation == expected_citation


def test_unrelated_question_returns_nothing():
    assert get_retriever().search("Do you have a rooftop bar?") == []


@pytest.mark.xfail(
    reason="Keyword search can't match 'charge' to 'charging' or 'puppy' "
    "to 'dog'. Fixed later by adding embedding (semantic) search.",
    strict=True,
)
@pytest.mark.parametrize(
    ("question", "expected_citation"),
    [
        ("Where can I charge my electric car?", "parking.md > Electric vehicle charging"),
        ("Can I have a puppy?", "pets.md > Allowed pets"),
    ],
)
def test_known_keyword_search_limits(question, expected_citation):
    results = get_retriever().search(question)
    assert results and results[0][0].citation == expected_citation

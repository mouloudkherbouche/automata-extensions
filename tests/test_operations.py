"""Tests du mixin d'opérations : complete, complemented, product, mirror."""

import pytest
from exemples import (
    all_words,
    dfa_even_a,
    dfa_mult3_a,
    dfa_no_word,
    dfa_only_epsilon_word,
    dfa_partial,
    nfa_deterministic,
    nfa_ends_with_ab,
    nfa_with_epsilon,
)

from automata_extensions.fa import ExtendedDFA, ExtendedNFA

WORDS = list(all_words({"a", "b"}, 6))


# ----------------------------------------------------------------------
# Déterminisme
# ----------------------------------------------------------------------
def test_is_deterministic():
    assert dfa_even_a().is_deterministic()
    assert dfa_partial().is_deterministic()  # partiel mais déterministe
    assert nfa_deterministic().is_deterministic()
    assert not nfa_ends_with_ab().is_deterministic()  # choix sur a
    assert not nfa_with_epsilon().is_deterministic()  # epsilon


# ----------------------------------------------------------------------
# Complétude et complétion
# ----------------------------------------------------------------------
def test_is_complete():
    assert dfa_even_a().is_complete()
    assert not dfa_partial().is_complete()
    assert not dfa_no_word().is_complete()
    assert not nfa_ends_with_ab().is_complete()


def test_complete_adds_sink_state():
    dfa = dfa_partial()
    full = dfa.complete()
    assert isinstance(full, ExtendedDFA)
    assert full.is_complete()
    assert full.states == dfa.states | {"sink"}
    assert "sink" not in full.final_states


def test_complete_preserves_language():
    dfa = dfa_partial()
    full = dfa.complete()
    for word in WORDS:
        assert full.accepts_input(word) == dfa.accepts_word(word)


def test_complete_on_complete_automaton_adds_nothing():
    dfa = dfa_even_a()
    assert dfa.complete().states == dfa.states


def test_complete_does_not_modify_self():
    dfa = dfa_partial()
    before = frozenset(dfa.states)
    dfa.complete()
    assert dfa.states == before
    assert not dfa.is_complete()


def test_complete_chooses_fresh_sink_name():
    dfa = ExtendedDFA(
        states={"sink", "t"},
        input_symbols={"a"},
        transitions={"sink": {"a": "t"}, "t": {}},
        initial_state="sink",
        final_states={"t"},
        allow_partial=True,
    )
    full = dfa.complete()
    assert full.states == {"sink", "t", "sink_"}
    assert full.is_complete()


def test_complete_nfa():
    nfa = nfa_ends_with_ab()
    full = nfa.complete()
    assert isinstance(full, ExtendedNFA)
    assert full.is_complete()
    for word in WORDS:
        assert full.accepts_input(word) == nfa.accepts_input(word)


def test_complete_single_state_empty_language():
    full = dfa_no_word().complete()
    assert full.is_complete()
    assert full.is_empty()


# ----------------------------------------------------------------------
# Complément
# ----------------------------------------------------------------------
def test_complemented_complete_dfa():
    dfa = dfa_even_a()
    comp = dfa.complemented()
    for word in WORDS:
        assert comp.accepts_input(word) != dfa.accepts_input(word)


def test_complemented_partial_dfa_completes_first():
    dfa = dfa_partial()
    comp = dfa.complemented()
    assert comp.is_complete()
    for word in WORDS:
        assert comp.accepts_input(word) != dfa.accepts_word(word)


def test_complemented_twice_gives_same_language():
    dfa = dfa_partial()
    twice = dfa.complemented().complemented()
    for word in WORDS:
        assert twice.accepts_input(word) == dfa.accepts_word(word)


def test_complemented_of_empty_language_is_universal():
    comp = dfa_no_word().complemented()
    assert all(comp.accepts_input(w) for w in WORDS)


def test_complemented_nfa_not_supported():
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().complemented()


# ----------------------------------------------------------------------
# Produit
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "rule, expected",
    [
        ("and", lambda x, y: x and y),
        ("or", lambda x, y: x or y),
        ("diff", lambda x, y: x and not y),
        ("xor", lambda x, y: x != y),
    ],
)
def test_product_rules(rule, expected):
    even, mult3 = dfa_even_a(), dfa_mult3_a()
    prod = even.product(mult3, rule)
    assert isinstance(prod, ExtendedDFA)
    for word in WORDS:
        assert prod.accepts_input(word) == expected(
            even.accepts_input(word), mult3.accepts_input(word)
        )


def test_product_intersection_is_multiple_of_six():
    prod = dfa_even_a().product(dfa_mult3_a())
    assert prod.accepts_input("aaaaaa")
    assert prod.accepts_input("")
    assert not prod.accepts_input("aaa")
    assert not prod.accepts_input("aa")
    assert len(prod.states) == 6  # 2 x 3 paires toutes accessibles


def test_product_is_lazy():
    # Avec lui-même, seules les paires (q, q) sont accessibles.
    prod = dfa_even_a().product(dfa_even_a())
    assert len(prod.states) == 2
    assert prod.states == {("e", "e"), ("o", "o")}


def test_product_with_partial_automata():
    prod = dfa_partial().product(dfa_partial(), "and")
    for word in WORDS:
        assert prod.accepts_input(word) == dfa_partial().accepts_word(word)


def test_product_different_alphabets():
    other = ExtendedDFA(
        states={"q"},
        input_symbols={"a", "b", "c"},
        transitions={"q": {"a": "q", "b": "q", "c": "q"}},
        initial_state="q",
        final_states={"q"},
    )
    with pytest.raises(ValueError):
        dfa_even_a().product(other)


def test_product_unknown_rule():
    with pytest.raises(ValueError):
        dfa_even_a().product(dfa_mult3_a(), "nand")


def test_product_nfa_not_supported():
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().product(dfa_even_a())


def test_product_does_not_modify_operands():
    even, mult3 = dfa_even_a(), dfa_mult3_a()
    even.product(mult3)
    assert even.states == {"e", "o"}
    assert mult3.states == {"0", "1", "2"}


# ----------------------------------------------------------------------
# Miroir
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "automaton",
    [dfa_partial(), dfa_even_a(), nfa_ends_with_ab(), nfa_with_epsilon()],
)
def test_mirror_language(automaton):
    mirrored = automaton.mirror()
    assert isinstance(mirrored, ExtendedNFA)
    for word in WORDS:
        expected = automaton.accepts_word(word[::-1])
        assert mirrored.accepts_word(word) == expected, word
        assert mirrored.accepts_input(word) == expected, word


def test_mirror_empty_language():
    mirrored = dfa_no_word().mirror()
    assert mirrored.is_empty()


def test_mirror_epsilon_language():
    mirrored = dfa_only_epsilon_word().mirror()
    assert mirrored.accepts_word("")
    assert not mirrored.accepts_word("a")


def test_mirror_does_not_modify_self():
    dfa = dfa_partial()
    dfa.mirror()
    assert dfa.states == {"q0", "q1", "q2"}

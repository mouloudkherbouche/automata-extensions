"""Tests du mixin de relations : inclusion, égalité, isomorphisme."""

import pytest
from exemples import (
    all_words,
    dfa_even_a,
    dfa_even_a_redundant,
    dfa_even_a_renamed,
    dfa_mult3_a,
    dfa_no_word,
    dfa_only_epsilon_word,
    dfa_partial,
    nfa_ends_with_ab,
)

from automata.fa.dfa import DFA
from automata_extensions.fa import ExtendedDFA


# ----------------------------------------------------------------------
# Égalité / équivalence
# ----------------------------------------------------------------------
def test_language_equals_same_automaton():
    assert dfa_even_a().language_equals(dfa_even_a())


def test_language_equals_non_minimal_version():
    assert dfa_even_a().language_equals(dfa_even_a_redundant())
    assert dfa_even_a_redundant().is_equivalent(dfa_even_a())


def test_language_equals_different_languages():
    assert not dfa_even_a().language_equals(dfa_mult3_a())


def test_language_equals_partial_vs_completed():
    dfa = dfa_partial()
    assert dfa.language_equals(dfa.complete())


def test_language_equals_empty_languages():
    assert dfa_no_word().language_equals(dfa_no_word())
    assert not dfa_no_word().language_equals(dfa_only_epsilon_word())


def test_language_equals_with_plain_automata_lib_dfa():
    plain = DFA(
        states={"x", "y"},
        input_symbols={"a", "b"},
        transitions={"x": {"a": "y", "b": "x"}, "y": {"a": "x", "b": "y"}},
        initial_state="x",
        final_states={"x"},
    )
    assert dfa_even_a().language_equals(plain)
    assert not dfa_mult3_a().language_equals(plain)


def test_relations_different_alphabets_raise():
    other = ExtendedDFA(
        states={"q"},
        input_symbols={"a"},
        transitions={"q": {"a": "q"}},
        initial_state="q",
        final_states={"q"},
    )
    with pytest.raises(ValueError):
        dfa_even_a().language_equals(other)


def test_relations_nfa_not_supported():
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().language_equals(dfa_even_a())


# ----------------------------------------------------------------------
# Inclusion
# ----------------------------------------------------------------------
def test_language_subset():
    even, mult3 = dfa_even_a(), dfa_mult3_a()
    mult6 = even.product(mult3, "and")
    assert mult6.language_subset(even)
    assert mult6.language_subset(mult3)
    assert not even.language_subset(mult6)
    assert not even.language_subset(mult3)


def test_language_subset_reflexive_and_empty():
    even = dfa_even_a()
    assert even.language_subset(even)
    assert dfa_no_word().language_subset(even)
    assert not even.language_subset(dfa_no_word())


# ----------------------------------------------------------------------
# Disjonction
# ----------------------------------------------------------------------
def test_language_disjoint():
    even = dfa_even_a()
    assert even.language_disjoint(even.complemented())
    assert not even.language_disjoint(dfa_mult3_a())
    assert dfa_no_word().language_disjoint(even)


# ----------------------------------------------------------------------
# Mot qui distingue deux automates (contre-exemple)
# ----------------------------------------------------------------------
def test_distinguishing_word_is_shortest():
    even, mult3 = dfa_even_a(), dfa_mult3_a()
    word = even.distinguishing_word(mult3)
    assert word == "aa"
    assert even.accepts_input(word) != mult3.accepts_input(word)


def test_distinguishing_word_none_for_equivalent_automata():
    assert dfa_even_a().distinguishing_word(dfa_even_a_redundant()) is None


def test_distinguishing_word_can_be_empty_word():
    word = dfa_no_word().distinguishing_word(dfa_only_epsilon_word())
    assert word == ""
    assert word is not None


def test_distinguishing_word_is_valid_for_many_pairs():
    pairs = [
        (dfa_even_a(), dfa_mult3_a()),
        (dfa_partial(), dfa_partial().complemented()),
        (dfa_even_a(), dfa_even_a().complemented()),
    ]
    for left, right in pairs:
        word = left.distinguishing_word(right)
        assert word is not None
        assert left.accepts_word(word) != right.accepts_word(word)


def test_equivalence_agrees_with_brute_force():
    pairs = [
        (dfa_even_a(), dfa_even_a_redundant()),
        (dfa_even_a(), dfa_mult3_a()),
        (dfa_partial(), dfa_partial().complete()),
        (dfa_no_word(), dfa_only_epsilon_word()),
    ]
    for left, right in pairs:
        same = all(
            left.accepts_word(w) == right.accepts_word(w)
            for w in all_words({"a", "b"}, 7)
        )
        assert left.language_equals(right) == same


# ----------------------------------------------------------------------
# Isomorphisme
# ----------------------------------------------------------------------
def test_isomorphism_mapping():
    assert dfa_even_a().isomorphism(dfa_even_a_renamed()) == {"e": "x", "o": "y"}
    assert dfa_even_a().is_isomorphic(dfa_even_a_renamed())


def test_isomorphism_itself():
    assert dfa_mult3_a().is_isomorphic(dfa_mult3_a())
    assert dfa_partial().is_isomorphic(dfa_partial())


def test_isomorphism_equivalent_but_not_isomorphic():
    assert not dfa_even_a().is_isomorphic(dfa_even_a_redundant())


def test_isomorphism_different_final_states():
    other = ExtendedDFA(
        states={"x", "y"},
        input_symbols={"a", "b"},
        transitions={"x": {"a": "y", "b": "x"}, "y": {"a": "x", "b": "y"}},
        initial_state="x",
        final_states={"y"},
    )
    assert not dfa_even_a().is_isomorphic(other)


def test_isomorphism_different_structure():
    assert not dfa_even_a().is_isomorphic(dfa_mult3_a())
    assert not dfa_partial().is_isomorphic(dfa_partial().complete())


def test_isomorphism_different_alphabets():
    other = ExtendedDFA(
        states={"e", "o"},
        input_symbols={"a"},
        transitions={"e": {"a": "o"}, "o": {"a": "e"}},
        initial_state="e",
        final_states={"e"},
    )
    assert dfa_even_a().isomorphism(other) is None


def test_isomorphism_nfa_not_supported():
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().is_isomorphic(dfa_even_a())

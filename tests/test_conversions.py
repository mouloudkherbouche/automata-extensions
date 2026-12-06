"""Tests du mixin de conversions : determinize, epsilon, relabeled, universel."""

import pytest
from exemples import (
    all_words,
    dfa_even_a,
    dfa_mult3_a,
    dfa_no_word,
    dfa_partial,
    nfa_deterministic,
    nfa_ends_with_ab,
    nfa_with_epsilon,
)

from automata_extensions.fa import ExtendedDFA, ExtendedNFA

WORDS = list(all_words({"a", "b"}, 7))


def nfa_universal():
    """NFA qui accepte tous les mots sur {a, b}."""
    return ExtendedNFA(
        states={"q0"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q0"}, "b": {"q0"}}},
        initial_state="q0",
        final_states={"q0"},
    )


# ----------------------------------------------------------------------
# Déterminisation
# ----------------------------------------------------------------------
def test_determinize_nfa_gives_complete_dfa_with_same_language():
    nfa = nfa_ends_with_ab()
    dfa = nfa.determinize()
    assert isinstance(dfa, ExtendedDFA)
    assert dfa.is_deterministic()
    assert dfa.is_complete()
    for word in WORDS:
        assert dfa.accepts_input(word) == nfa.accepts_input(word), word


def test_determinize_builds_only_accessible_subsets():
    dfa = nfa_ends_with_ab().determinize()
    assert dfa.states == {
        frozenset({"q0"}),
        frozenset({"q0", "q1"}),
        frozenset({"q0", "q2"}),
    }
    assert dfa.initial_state == frozenset({"q0"})


def test_determinize_with_epsilon_transitions():
    nfa = nfa_with_epsilon()
    dfa = nfa.determinize()
    assert dfa.initial_state == frozenset({"q0", "q1"})  # epsilon-fermeture
    for word in WORDS:
        assert dfa.accepts_input(word) == nfa.accepts_input(word), word


def test_determinize_epsilon_cycle(nfa_cycle_epsilon):
    dfa = nfa_cycle_epsilon.determinize()
    assert dfa.accepts_input("")
    assert not dfa.accepts_input("a")


def test_determinize_keeps_empty_set_as_sink():
    dfa = nfa_deterministic().determinize()
    assert frozenset() in dfa.states
    assert dfa.is_complete()


def test_determinize_dfa_returns_equivalent_copy():
    original = dfa_partial()
    copy = original.determinize()
    assert copy is not original
    assert copy.language_equals(original)


def test_determinize_does_not_modify_self():
    nfa = nfa_ends_with_ab()
    nfa.determinize()
    assert nfa.states == {"q0", "q1", "q2"}


def test_to_dfa_is_determinize():
    nfa = nfa_ends_with_ab()
    assert nfa.to_dfa().states == nfa.determinize().states


def test_determinize_then_relations():
    dfa = nfa_ends_with_ab().determinize()
    assert dfa.language_subset(dfa)
    assert not dfa.language_equals(dfa_even_a())


# ----------------------------------------------------------------------
# Suppression des epsilon-transitions
# ----------------------------------------------------------------------
def test_remove_epsilon_keeps_language():
    nfa = nfa_with_epsilon()
    clean = nfa.remove_epsilon_transitions()
    assert isinstance(clean, ExtendedNFA)
    assert clean.states == nfa.states
    assert all(symbol != "" for _, symbol, _ in clean._edges())
    for word in WORDS:
        assert clean.accepts_input(word) == nfa.accepts_input(word), word


def test_remove_epsilon_makes_states_final_through_closure(nfa_cycle_epsilon):
    clean = nfa_cycle_epsilon.remove_epsilon_transitions()
    assert clean.final_states == {"p", "q"}
    assert clean.accepts_input("")


def test_remove_epsilon_on_nfa_without_epsilon_is_equivalent():
    nfa = nfa_ends_with_ab()
    clean = nfa.remove_epsilon_transitions()
    for word in WORDS:
        assert clean.accepts_input(word) == nfa.accepts_input(word)


def test_remove_epsilon_dfa_returns_copy():
    dfa = dfa_even_a()
    copy = dfa.remove_epsilon_transitions()
    assert copy is not dfa
    assert copy.language_equals(dfa)


# ----------------------------------------------------------------------
# Renommage
# ----------------------------------------------------------------------
def test_relabeled_names_and_language():
    nfa_dfa = nfa_ends_with_ab().determinize()
    renamed = nfa_dfa.relabeled()
    assert renamed.states == {"q0", "q1", "q2"}
    assert renamed.initial_state == "q0"
    assert renamed.language_equals(nfa_dfa)


def test_relabeled_custom_prefix_and_nfa():
    renamed = nfa_with_epsilon().relabeled("s")
    assert renamed.initial_state == "s0"
    assert all(str(q).startswith("s") for q in renamed.states)
    for word in WORDS:
        assert renamed.accepts_input(word) == nfa_with_epsilon().accepts_input(word)


def test_relabeled_handles_unreachable_states():
    dfa = ExtendedDFA(
        states={"a", "b", "z"},
        input_symbols={"x"},
        transitions={"a": {"x": "b"}, "b": {"x": "b"}, "z": {"x": "z"}},
        initial_state="a",
        final_states={"b"},
    )
    renamed = dfa.relabeled()
    assert renamed.states == {"q0", "q1", "q2"}
    assert renamed.accepts_input("x")


# ----------------------------------------------------------------------
# Langage universel
# ----------------------------------------------------------------------
def test_is_universal_dfa():
    assert not dfa_even_a().is_universal()
    assert not dfa_no_word().is_universal()
    union = dfa_even_a().product(dfa_even_a().complemented(), "or")
    assert union.is_universal()


def test_is_universal_nfa():
    assert nfa_universal().is_universal()
    assert not nfa_ends_with_ab().is_universal()


def test_is_universal_partial_dfa():
    assert not dfa_partial().is_universal()


def test_chain_mirror_determinize_complemented():
    chain = dfa_partial().mirror().determinize().complemented()
    for word in WORDS:
        assert chain.accepts_input(word) != dfa_partial().accepts_word(word[::-1])


def test_nfa_needs_determinize_for_relations():
    nfa = nfa_ends_with_ab()
    with pytest.raises(NotImplementedError):
        nfa.language_equals(dfa_mult3_a())
    assert not nfa.determinize().language_equals(dfa_mult3_a())

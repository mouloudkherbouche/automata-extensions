"""Tests du mixin de minimisation."""

import pytest
from exemples import (
    all_words,
    dfa_even_a,
    dfa_even_a_redundant,
    dfa_mult3_a,
    dfa_no_word,
    dfa_only_epsilon_word,
    dfa_partial,
    nfa_ends_with_ab,
)

from automata.fa.dfa import DFA
from automata_extensions.fa import ExtendedDFA

WORDS = list(all_words({"a", "b"}, 7))


def dfa_prefix_closed():
    """Langage préfixe-clos fini {epsilon, a, ab} (partiel, tout final)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {}},
        initial_state="q0",
        final_states={"q0", "q1", "q2"},
        allow_partial=True,
    )


def dfa_with_unreachable_state():
    return ExtendedDFA(
        states={"e", "o", "z"},
        input_symbols={"a", "b"},
        transitions={
            "e": {"a": "o", "b": "e"},
            "o": {"a": "e", "b": "o"},
            "z": {"a": "z", "b": "z"},
        },
        initial_state="e",
        final_states={"e"},
    )


# ----------------------------------------------------------------------
# États distinguables
# ----------------------------------------------------------------------
def test_distinguishable_pairs_redundant_automaton():
    pairs = dfa_even_a_redundant().distinguishable_pairs()
    assert frozenset({"s0", "s1"}) in pairs
    assert frozenset({"s0", "s3"}) in pairs
    assert frozenset({"s0", "s2"}) not in pairs  # équivalents
    assert frozenset({"s1", "s3"}) not in pairs  # équivalents
    assert len(pairs) == 4


def test_distinguishable_pairs_minimal_automaton():
    assert dfa_even_a().distinguishable_pairs() == {frozenset({"e", "o"})}


def test_distinguishable_pairs_single_state():
    assert dfa_only_epsilon_word().distinguishable_pairs() == {
        frozenset({"q0", "sink"})
    }


def test_distinguishable_pairs_include_sink_for_partial_dfa():
    pairs = dfa_partial().distinguishable_pairs()
    assert frozenset({"q0", "sink"}) in pairs


# ----------------------------------------------------------------------
# Classes d'équivalence
# ----------------------------------------------------------------------
def test_equivalence_classes_redundant_automaton():
    assert dfa_even_a_redundant().equivalence_classes() == {
        frozenset({"s0", "s2"}),
        frozenset({"s1", "s3"}),
    }


def test_equivalence_classes_minimal_automaton_are_singletons():
    assert dfa_mult3_a().equivalence_classes() == {
        frozenset({"0"}),
        frozenset({"1"}),
        frozenset({"2"}),
    }


def test_equivalence_classes_form_a_partition():
    for dfa in [dfa_even_a_redundant(), dfa_partial(), dfa_with_unreachable_state()]:
        classes = dfa.equivalence_classes()
        covered = set().union(*classes)
        assert covered == set(dfa.complete().states)
        assert sum(len(c) for c in classes) == len(covered)  # classes disjointes


@pytest.mark.parametrize(
    "automaton",
    [
        dfa_even_a_redundant(),
        dfa_mult3_a(),
        dfa_partial(),
        dfa_with_unreachable_state(),
        dfa_no_word(),
        dfa_even_a().product(dfa_mult3_a()),
    ],
)
def test_two_methods_agree(automaton):
    """Le remplissage de table et le raffinement de Moore doivent concorder."""
    marked = automaton.distinguishable_pairs()
    classes = automaton.equivalence_classes()
    for cls in classes:
        for q in cls:
            expected = {q} | {
                p
                for p in set().union(*classes)
                if p != q and frozenset({p, q}) not in marked
            }
            assert cls == expected


# ----------------------------------------------------------------------
# Minimalité
# ----------------------------------------------------------------------
def test_is_minimal():
    assert dfa_even_a().is_minimal()
    assert dfa_mult3_a().is_minimal()
    assert not dfa_even_a_redundant().is_minimal()


def test_is_minimal_false_with_unreachable_state():
    assert not dfa_with_unreachable_state().is_minimal()


def test_is_minimal_partial_dfa_is_checked_after_completion():
    assert dfa_partial().is_minimal()


def test_is_minimal_nfa_not_supported():
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().is_minimal()


# ----------------------------------------------------------------------
# Minimisation
# ----------------------------------------------------------------------
def test_minimize_redundant_automaton():
    minimal = dfa_even_a_redundant().minimize()
    assert len(minimal.states) == 2
    assert minimal.is_minimal()
    assert minimal.is_complete()
    assert minimal.is_isomorphic(dfa_even_a())


def test_minimize_preserves_language():
    for dfa in [
        dfa_even_a_redundant(),
        dfa_partial(),
        dfa_with_unreachable_state(),
        dfa_even_a().product(dfa_mult3_a()),
    ]:
        minimal = dfa.minimize()
        for word in WORDS:
            assert minimal.accepts_input(word) == dfa.accepts_word(word), word


def test_minimize_removes_unreachable_states():
    assert len(dfa_with_unreachable_state().minimize().states) == 2


def test_minimize_partial_dfa_adds_sink_class():
    assert len(dfa_partial().minimize().states) == 4


def test_minimize_product_keeps_six_states():
    assert len(dfa_even_a().product(dfa_mult3_a()).minimize().states) == 6


def test_minimize_is_idempotent():
    once = dfa_even_a_redundant().minimize()
    assert once.minimize().is_isomorphic(once)


def test_minimize_empty_and_universal_languages():
    empty = dfa_no_word().minimize()
    assert len(empty.states) == 1 and empty.is_empty()
    universal = dfa_even_a().product(dfa_even_a().complemented(), "or").minimize()
    assert len(universal.states) == 1 and universal.is_universal()


def test_minimize_rename_false_keeps_classes_as_states():
    minimal = dfa_even_a_redundant().minimize(rename=False)
    assert minimal.states == {frozenset({"s0", "s2"}), frozenset({"s1", "s3"})}


def test_minimize_does_not_modify_self():
    dfa = dfa_even_a_redundant()
    dfa.minimize()
    assert dfa.states == {"s0", "s1", "s2", "s3"}


def test_minimize_nfa_after_determinize():
    nfa = nfa_ends_with_ab()
    minimal = nfa.determinize().minimize()
    assert len(minimal.states) == 3
    for word in WORDS:
        assert minimal.accepts_input(word) == nfa.accepts_input(word)
    with pytest.raises(NotImplementedError):
        nfa.minimize()


def test_minimize_composes_with_mirror_and_determinize():
    result = dfa_partial().mirror().determinize().minimize()
    for word in WORDS:
        assert result.accepts_input(word) == dfa_partial().accepts_word(word[::-1])


@pytest.mark.skipif(not hasattr(DFA, "minify"), reason="DFA.minify indisponible")
def test_minimize_same_size_as_automata_lib_minify():
    for dfa in [dfa_even_a_redundant(), dfa_mult3_a(), dfa_with_unreachable_state()]:
        assert len(dfa.minimize().states) == len(dfa.minify().states)


# ----------------------------------------------------------------------
# Langages préfixe-clos
# ----------------------------------------------------------------------
def test_is_prefix_closed():
    assert dfa_prefix_closed().is_prefix_closed()
    assert dfa_only_epsilon_word().is_prefix_closed()
    assert dfa_no_word().is_prefix_closed()  # langage vide
    assert not dfa_partial().is_prefix_closed()
    assert not dfa_even_a().is_prefix_closed()


def test_is_prefix_closed_matches_brute_force():
    for dfa in [dfa_prefix_closed(), dfa_partial(), dfa_even_a(), dfa_no_word()]:
        brute = all(
            dfa.accepts_word(w[:i])
            for w in WORDS
            if dfa.accepts_word(w)
            for i in range(len(w) + 1)
        )
        assert dfa.is_prefix_closed() == brute


def test_largest_prefix_closed_sublanguage():
    dfa = dfa_even_a()
    core = dfa.largest_prefix_closed_sublanguage()
    assert core.is_prefix_closed()
    for word in WORDS:
        expected = all(dfa.accepts_word(word[:i]) for i in range(len(word) + 1))
        assert core.accepts_word(word) == expected, word


def test_largest_prefix_closed_sublanguage_of_prefix_closed_is_same_language():
    dfa = dfa_prefix_closed()
    assert dfa.largest_prefix_closed_sublanguage().language_equals(dfa)


def test_largest_prefix_closed_sublanguage_empty_when_initial_not_final():
    core = dfa_partial().largest_prefix_closed_sublanguage()
    assert core.is_empty()


def test_prefix_closed_functions_reject_nfa():
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().is_prefix_closed()
    with pytest.raises(NotImplementedError):
        nfa_ends_with_ab().largest_prefix_closed_sublanguage()

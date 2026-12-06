"""Tests du mixin d'opérations sur les langages."""

import pytest
from exemples import (
    all_words,
    dfa_even_a,
    dfa_mult3_a,
    dfa_no_word,
    dfa_partial,
    nfa_ends_with_ab,
    nfa_with_epsilon,
)

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA
from automata_extensions.fa import ExtendedDFA, ExtendedNFA

WORDS = list(all_words({"a", "b"}, 6))


def accepts(automaton, word):
    return automaton.accepts_input(word)


def other_alphabet_dfa():
    return ExtendedDFA(
        states={"q"},
        input_symbols={"a", "b", "c"},
        transitions={"q": {"a": "q", "b": "q", "c": "q"}},
        initial_state="q",
        final_states={"q"},
    )


# ----------------------------------------------------------------------
# Union, intersection, différence
# ----------------------------------------------------------------------
def test_union_of_two_dfa_is_a_dfa():
    even, mult3 = dfa_even_a(), dfa_mult3_a()
    union = even.language_union(mult3)
    assert isinstance(union, ExtendedDFA)
    for word in WORDS:
        assert accepts(union, word) == (accepts(even, word) or accepts(mult3, word))


def test_union_with_nfa_is_an_nfa():
    even, ends = dfa_even_a(), nfa_ends_with_ab()
    union = even.language_union(ends)
    assert isinstance(union, ExtendedNFA)
    for word in WORDS:
        assert accepts(union, word) == (accepts(even, word) or accepts(ends, word))


def test_union_of_two_nfa_with_epsilon():
    left, right = nfa_with_epsilon(), nfa_ends_with_ab()
    union = left.language_union(right)
    for word in WORDS:
        assert accepts(union, word) == (accepts(left, word) or accepts(right, word))


def test_union_with_empty_language_is_identity():
    even = dfa_even_a()
    assert even.language_union(dfa_no_word()).language_equals(even)


def test_intersection_and_difference():
    even, ends = dfa_even_a(), nfa_ends_with_ab()
    inter = even.language_intersection(ends)
    diff = even.language_difference(ends)
    assert isinstance(inter, ExtendedDFA) and isinstance(diff, ExtendedDFA)
    for word in WORDS:
        in_even, in_ends = accepts(even, word), accepts(ends, word)
        assert accepts(inter, word) == (in_even and in_ends)
        assert accepts(diff, word) == (in_even and not in_ends)


def test_operations_accept_plain_automata_lib_automata():
    plain_dfa = DFA(
        states={"x", "y"},
        input_symbols={"a", "b"},
        transitions={"x": {"a": "y", "b": "x"}, "y": {"a": "x", "b": "y"}},
        initial_state="x",
        final_states={"x"},
    )
    plain_nfa = NFA(
        states={"p", "q"},
        input_symbols={"a", "b"},
        transitions={"p": {"a": {"q"}, "b": {"p"}}, "q": {}},
        initial_state="p",
        final_states={"q"},
    )
    assert dfa_mult3_a().language_union(plain_dfa).language_equals(
        dfa_mult3_a().language_union(dfa_even_a())
    )
    for word in WORDS:
        union = dfa_even_a().language_union(plain_nfa)
        assert accepts(union, word) == (
            accepts(dfa_even_a(), word) or accepts(plain_nfa, word)
        )


@pytest.mark.parametrize(
    "operation",
    ["language_union", "language_intersection", "language_difference", "language_concatenation"],
)
def test_binary_operations_reject_different_alphabets(operation):
    with pytest.raises(ValueError):
        getattr(dfa_even_a(), operation)(other_alphabet_dfa())


def test_operations_do_not_modify_operands():
    even, ends = dfa_even_a(), nfa_ends_with_ab()
    even.language_union(ends)
    even.language_concatenation(ends)
    ends.language_star()
    assert even.states == {"e", "o"}
    assert ends.states == {"q0", "q1", "q2"}


# ----------------------------------------------------------------------
# Concaténation et étoile
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "left, right",
    [
        (dfa_even_a(), nfa_ends_with_ab()),
        (nfa_ends_with_ab(), dfa_partial()),
        (nfa_with_epsilon(), dfa_mult3_a()),
        (dfa_no_word(), dfa_even_a()),
    ],
)
def test_concatenation(left, right):
    result = left.language_concatenation(right)
    assert isinstance(result, ExtendedNFA)
    for word in WORDS:
        expected = any(
            accepts(left, word[:i]) and accepts(right, word[i:])
            for i in range(len(word) + 1)
        )
        assert accepts(result, word) == expected, word


def in_star(automaton, word):
    """Appartenance à L* par programmation dynamique (référence)."""
    reach = [True] + [False] * len(word)
    for j in range(1, len(word) + 1):
        reach[j] = any(reach[i] and accepts(automaton, word[i:j]) for i in range(j))
    return reach[len(word)]


@pytest.mark.parametrize(
    "automaton", [nfa_ends_with_ab(), dfa_partial(), dfa_even_a(), dfa_no_word()]
)
def test_star(automaton):
    result = automaton.language_star()
    assert isinstance(result, ExtendedNFA)
    assert accepts(result, "")  # le mot vide appartient toujours à L*
    for word in WORDS:
        assert accepts(result, word) == in_star(automaton, word), word


# ----------------------------------------------------------------------
# Quotients
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "automaton",
    [dfa_even_a(), dfa_partial(), dfa_mult3_a(), nfa_ends_with_ab(), nfa_with_epsilon()],
)
@pytest.mark.parametrize("prefix", ["", "a", "b", "ab", "ba", "aa"])
def test_left_quotient(automaton, prefix):
    quotient = automaton.left_quotient_by_word(prefix)
    assert isinstance(quotient, type(automaton))
    for word in WORDS:
        assert accepts(quotient, word) == accepts(automaton, prefix + word), word


@pytest.mark.parametrize(
    "automaton",
    [dfa_even_a(), dfa_partial(), dfa_mult3_a(), nfa_ends_with_ab(), nfa_with_epsilon()],
)
@pytest.mark.parametrize("suffix", ["", "a", "b", "ab", "ba", "aa"])
def test_right_quotient(automaton, suffix):
    quotient = automaton.right_quotient_by_word(suffix)
    assert isinstance(quotient, type(automaton))
    for word in WORDS:
        assert accepts(quotient, word) == accepts(automaton, word + suffix), word


def test_left_quotient_blocking_gives_empty_language():
    assert dfa_partial().left_quotient_by_word("b").is_empty()


def test_left_quotient_of_dfa_keeps_only_accessible_states():
    quotient = dfa_partial().left_quotient_by_word("ab")
    assert quotient.states == {"q2"}
    assert quotient.accepts_input("aaa")


def test_quotient_by_word_outside_alphabet():
    with pytest.raises(ValueError):
        dfa_even_a().left_quotient_by_word("c")
    with pytest.raises(ValueError):
        dfa_even_a().right_quotient_by_word("c")


def test_quotients_do_not_modify_self():
    dfa = dfa_partial()
    dfa.left_quotient_by_word("a")
    dfa.right_quotient_by_word("a")
    assert dfa.states == {"q0", "q1", "q2"}
    assert dfa.initial_state == "q0"

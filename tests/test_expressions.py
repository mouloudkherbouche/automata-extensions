"""Tests automate -> expression régulière (élimination d'états et Arden)."""

import pytest

from automata_extensions.regex import EMPTY, EPSILON, Regex
from exemples import (
    all_words, dfa_even_a, dfa_mult3_a, dfa_no_word, dfa_only_epsilon_word,
    dfa_partial, nfa_ends_with_ab, nfa_with_epsilon,
)

AUTOMATA = [dfa_even_a, dfa_mult3_a, dfa_partial, nfa_ends_with_ab, nfa_with_epsilon]
METHODS = ["regex_by_state_elimination", "regex_by_arden"]


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("builder", AUTOMATA, ids=lambda b: b.__name__)
def test_regex_has_same_language(builder, method):
    automaton = builder()
    expr = getattr(automaton, method)()
    for word in all_words(automaton.input_symbols, 7):
        assert expr.matches(word) == automaton.accepts_word(word), (word, str(expr))


@pytest.mark.parametrize("method", METHODS)
def test_empty_and_epsilon_languages(method):
    assert getattr(dfa_no_word(), method)() == EMPTY
    assert getattr(dfa_only_epsilon_word(), method)() == EPSILON


@pytest.mark.parametrize("method", METHODS)
def test_round_trip_regex_dfa_regex(method):
    expr = Regex.parse("(a|b)*ab")
    dfa = expr.brzozowski_automaton()
    back = getattr(dfa, method)()
    assert dfa.language_equals(back.brzozowski_automaton({"a", "b"}))


def test_order_changes_expression_not_language():
    dfa = dfa_mult3_a()
    first = dfa.regex_by_state_elimination(order=["0", "1", "2"])
    second = dfa.regex_by_state_elimination(order=["2", "1", "0"])
    for word in all_words({"a", "b"}, 6):
        assert first.matches(word) == second.matches(word)


def test_elimination_steps():
    steps = dfa_even_a().state_elimination_steps()
    assert [s for s, _ in steps] == [None, "e", "o"]
    assert steps[0][1][("ini", "e")] == EPSILON
    assert len(steps[-1][1]) == 1


def test_bad_order_rejected():
    with pytest.raises(ValueError):
        dfa_even_a().regex_by_state_elimination(order=["e"])


def test_equation_system():
    system = dfa_even_a().equation_system()
    coefs, const = system["e"]
    assert const == EPSILON and system["o"][1] == EMPTY
    assert str(coefs["o"]) == "a" and str(coefs["e"]) == "b"


def test_original_unchanged():
    dfa = dfa_even_a()
    before = dfa.transitions
    dfa.regex_by_arden()
    assert dfa.transitions == before

"""Tests du mixin de simulation : epsilon-fermeture, trace, run, accepts_word."""

import pytest
from exemples import (
    all_words,
    dfa_even_a,
    dfa_only_epsilon_word,
    dfa_partial,
    nfa_ends_with_ab,
    nfa_with_epsilon,
)


def test_epsilon_closure_with_epsilon_transitions():
    nfa = nfa_with_epsilon()
    assert nfa.epsilon_closure({"q0"}) == {"q0", "q1"}
    assert nfa.epsilon_closure({"q2"}) == {"q2"}
    assert nfa.epsilon_closure({"q0", "q2"}) == {"q0", "q1", "q2"}
    assert nfa.epsilon_closure_of("q0") == {"q0", "q1"}


def test_epsilon_closure_chain_and_cycle(nfa_cycle_epsilon):
    assert nfa_cycle_epsilon.epsilon_closure_of("p") == {"p", "q"}
    assert nfa_cycle_epsilon.epsilon_closure_of("q") == {"p", "q"}


def test_epsilon_closure_of_dfa_is_identity():
    dfa = dfa_even_a()
    assert dfa.epsilon_closure({"e", "o"}) == {"e", "o"}
    assert dfa.epsilon_closure(set()) == frozenset()


def test_epsilon_closure_unknown_state():
    with pytest.raises(ValueError):
        nfa_with_epsilon().epsilon_closure({"zzz"})


def test_trace_dfa():
    dfa = dfa_partial()
    assert dfa.trace("ab") == (
        frozenset({"q0"}),
        frozenset({"q1"}),
        frozenset({"q2"}),
    )
    assert dfa.trace("") == (frozenset({"q0"}),)


def test_trace_stops_on_blocking():
    steps = dfa_partial().trace("bab")
    assert steps == (frozenset({"q0"}), frozenset())


def test_trace_nfa_keeps_active_state_sets():
    nfa = nfa_ends_with_ab()
    assert nfa.trace("aab") == (
        frozenset({"q0"}),
        frozenset({"q0", "q1"}),
        frozenset({"q0", "q1"}),
        frozenset({"q0", "q2"}),
    )


def test_trace_nfa_applies_epsilon_closure():
    steps = nfa_with_epsilon().trace("a")
    assert steps[0] == {"q0", "q1"}
    assert steps[1] == {"q0", "q1"}


def test_trace_invalid_symbol():
    with pytest.raises(ValueError):
        dfa_even_a().trace("abc")


def test_run_text():
    assert dfa_partial().run("aba") == "q0 → q1 → q2 → q2 → accept"
    assert dfa_partial().run("b") == "q0 → ∅ → reject"
    assert dfa_partial().run("a") == "q0 → q1 → reject"
    assert dfa_only_epsilon_word().run("") == "q0 → accept"


def test_run_text_nfa_uses_braces():
    assert nfa_ends_with_ab().run("ab") == "q0 → {q0, q1} → {q0, q2} → accept"


@pytest.mark.parametrize(
    "automaton",
    [
        dfa_even_a(),
        dfa_partial(),
        dfa_only_epsilon_word(),
        nfa_ends_with_ab(),
        nfa_with_epsilon(),
    ],
)
def test_accepts_word_agrees_with_automata_lib(automaton):
    for word in all_words(automaton.input_symbols, 6):
        assert automaton.accepts_word(word) == automaton.accepts_input(word), word

"""Tests des grammaires régulières, dérivations et arbres de dérivation."""

import pytest

from automata_extensions.grammar import RegularGrammar, Tree
from exemples import all_words, dfa_even_a, dfa_partial, nfa_ends_with_ab, nfa_with_epsilon

TEXT = """
S -> aS | bA | ε
A -> bA | a
"""


@pytest.fixture
def grammar():
    return RegularGrammar.from_text(TEXT)


def test_from_text(grammar):
    assert grammar.start == "S"
    assert grammar.variables == {"S", "A"}
    assert grammar.terminals == {"a", "b"}
    assert ("a", "S") in grammar.productions["S"]
    assert ("", None) in grammar.productions["S"]
    assert str(RegularGrammar.from_text(str(grammar))) == str(grammar)


@pytest.mark.parametrize("bad", ["", "S aS", "S -> aSb"])
def test_from_text_errors(bad):
    with pytest.raises(ValueError):
        RegularGrammar.from_text(bad)


def test_unknown_start():
    with pytest.raises(ValueError):
        RegularGrammar({"S": ["a"]}, "T")


def test_to_nfa_matches_generation(grammar):
    nfa = grammar.to_nfa()
    for word in all_words({"a", "b"}, 7):
        assert nfa.accepts_word(word) == grammar.generates(word), word


def test_to_dfa_and_regex(grammar):
    dfa = grammar.to_dfa()
    expr = grammar.to_regex()
    for word in all_words({"a", "b"}, 6):
        assert dfa.accepts_word(word) == grammar.generates(word)
        assert expr.matches(word) == grammar.generates(word)


def test_multi_terminal_and_unit_rules():
    grammar = RegularGrammar({"S": ["abS", "T"], "T": ["c", "ε"]}, "S")
    assert grammar.generates("") and grammar.generates("c") and grammar.generates("ababc")
    assert not grammar.generates("a") and not grammar.generates("cc")
    assert grammar.to_nfa().accepts_word("abc")


def test_unit_cycle_terminates():
    grammar = RegularGrammar({"S": ["T", "a"], "T": ["S"]}, "S")
    assert grammar.generates("a")
    assert not grammar.generates("b" if "b" in grammar.terminals else "aa")


@pytest.mark.parametrize("builder", [dfa_even_a, dfa_partial, nfa_ends_with_ab, nfa_with_epsilon])
def test_automaton_to_grammar_roundtrip(builder):
    automaton = builder()
    grammar = automaton.to_grammar()
    assert grammar.start == "S"
    for word in all_words(automaton.input_symbols, 6):
        assert grammar.generates(word) == automaton.accepts_word(word), word
    back = grammar.to_nfa()
    for word in all_words(automaton.input_symbols, 6):
        assert back.accepts_word(word) == automaton.accepts_word(word)


def test_derivation(grammar):
    assert grammar.derivation("") == ["S", ""]
    assert grammar.derivation("aba") == ["S", "aS", "abA", "aba"]
    assert grammar.derivation("bb") is None


def test_derivation_tree(grammar):
    tree = grammar.derivation_tree("aba")
    assert isinstance(tree, Tree)
    assert tree.label == "S" and tree.yield_word() == "aba"
    assert tree.depth() == 3
    assert grammar.derivation_tree("bb") is None
    assert grammar.derivation_tree("").children == (Tree("ε"),)


def test_tree_rendering(grammar):
    tree = grammar.derivation_tree("ab" + "a")
    text = tree.to_text()
    assert text.splitlines()[0] == "S" and "└── " in text and "├── " in text
    dot = tree.to_dot()
    assert dot.startswith("digraph")
    assert dot.count("->") == dot.count("[label=") - 1  # un arc par nœud sauf la racine


def test_immutable_view(grammar):
    grammar.productions["S"] = frozenset()
    assert grammar.productions["S"]

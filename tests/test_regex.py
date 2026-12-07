"""Tests du module d'expressions régulières (syntaxe, dérivées, Thompson,
automate de Brzozowski)."""

import pytest

from automata_extensions.regex import (
    EMPTY, EPSILON, Regex, Symbol, concat, star, union, union_all, word_regex,
)
from exemples import all_words

SIGMA = {"a", "b"}
EXPRESSIONS = ["ε", "∅", "a", "a|b", "ab", "a*", "(a|b)*ab", "a*b*", "(ab)*|b",
               "(a|b)*a(a|b)", "(aa|b)*", "a(b|ε)a*"]


def language(expr, length=6):
    return {w for w in all_words(SIGMA, length) if expr.matches(w)}


def test_parse_and_str_roundtrip():
    for text in EXPRESSIONS:
        expr = Regex.parse(text)
        assert Regex.parse(str(expr)) == expr


def test_parse_aliases():
    assert Regex.parse("a+b") == Regex.parse("a|b")
    assert Regex.parse("&") == EPSILON
    assert Regex.parse("#") == EMPTY


@pytest.mark.parametrize("bad", ["", "(a", "a)", "*a", "a|", "|a", "()"])
def test_parse_errors(bad):
    with pytest.raises(ValueError):
        Regex.parse(bad)


def test_precedence():
    assert Regex.parse("ab*") == concat(Symbol("a"), star(Symbol("b")))
    assert str(Regex.parse("(a|b)*")) == "(a|b)*"
    assert str(Regex.parse("a(b|c)")) == "a(b|c)"


def test_smart_constructors():
    a, b = Symbol("a"), Symbol("b")
    assert union(a, EMPTY) == a
    assert union(a, a) == a
    assert union(a, b) == union(b, a)
    assert union(union(a, b), a) == union(a, b)
    assert concat(EPSILON, a) == a
    assert concat(a, EMPTY) == EMPTY
    assert star(EMPTY) == EPSILON
    assert star(star(a)) == star(a)
    assert union_all([]) == EMPTY
    assert word_regex("") == EPSILON
    assert word_regex("ab") == concat(a, b)


def test_nullable_and_alphabet_and_size():
    assert Regex.parse("a*").nullable()
    assert not Regex.parse("a|b").nullable()
    assert Regex.parse("a|ε").nullable()
    assert Regex.parse("(a|b)c*").alphabet() == frozenset("abc")
    assert Regex.parse("ab").size() == 3


def test_derivatives():
    expr = Regex.parse("(a|b)*ab")
    assert expr.derivative("a") == Regex.parse("(a|b)*ab|b")
    assert Regex.parse("a").derivative("a") == EPSILON
    assert Regex.parse("a").derivative("b") == EMPTY
    assert Regex.parse("a*").derivative("a") == Regex.parse("a*")
    assert expr.derivative_word("") == expr


def test_matches():
    expr = Regex.parse("(a|b)*ab")
    assert expr.matches("aab") and expr.matches("ab")
    assert not expr.matches("") and not expr.matches("aba")


@pytest.mark.parametrize("text", EXPRESSIONS)
def test_thompson_matches_derivatives(text):
    expr = Regex.parse(text)
    nfa = expr.to_nfa(SIGMA)
    for word in all_words(SIGMA, 6):
        assert nfa.accepts_word(word) == expr.matches(word), (text, word)


def test_thompson_size_bound():
    expr = Regex.parse("(a|b)*ab")
    assert len(expr.to_nfa().states) <= 2 * expr.size()


def test_thompson_alphabet_checked():
    with pytest.raises(ValueError):
        Regex.parse("ab").to_nfa({"a"})


@pytest.mark.parametrize("text", EXPRESSIONS)
def test_brzozowski_automaton(text):
    expr = Regex.parse(text)
    dfa = expr.brzozowski_automaton(SIGMA)
    assert dfa.is_complete()
    for word in all_words(SIGMA, 6):
        assert dfa.accepts_word(word) == expr.matches(word), (text, word)


def test_brzozowski_is_finite_and_small():
    dfa = Regex.parse("(a|b)*ab").brzozowski_automaton()
    assert len(dfa.states) <= 4
    assert dfa.minimize().states.__len__() == 3

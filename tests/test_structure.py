"""Tests : classes de Myhill-Nerode, automate résiduel, monoïde syntaxique,
morphismes, lemme d'Arden."""

import pytest

from automata_extensions.morphism import Morphism
from automata_extensions.regex import EMPTY, EPSILON, Regex, arden_lemma
from exemples import (
    all_words, dfa_even_a, dfa_even_a_redundant, dfa_mult3_a, dfa_partial,
    nfa_ends_with_ab, nfa_with_epsilon,
)

SIGMA = {"a", "b"}


def test_residual_automaton_names_and_language():
    dfa = dfa_even_a_redundant()
    residual = dfa.residual_automaton()
    assert residual.states == {"ε", "a"}
    assert residual.initial_state == "ε" and residual.final_states == {"ε"}
    assert residual.is_complete() and residual.is_minimal()
    assert residual.language_equals(dfa)


def test_nerode_index_and_representatives():
    assert dfa_even_a_redundant().nerode_index() == 2
    assert dfa_mult3_a().nerode_representatives() == ("", "a", "aa")
    assert dfa_partial().nerode_index() == 4  # avec l'état puits
    assert nfa_ends_with_ab().nerode_representatives() == ("", "a", "ab")


def test_nerode_equivalence():
    dfa = dfa_mult3_a()
    assert dfa.nerode_equivalent("aaa", "") and dfa.nerode_equivalent("ba", "ab")
    assert not dfa.nerode_equivalent("a", "aa")
    assert dfa.residual_of("aaaa") == "a"
    with pytest.raises(ValueError):
        dfa.residual_of("c")


def test_nerode_classes_partition():
    dfa = dfa_mult3_a()
    classes = dfa.nerode_classes()
    assert set(classes) == {"", "a", "aa"}
    for word in all_words(SIGMA, 6):
        owners = [rep for rep, expr in classes.items() if expr.matches(word)]
        assert owners == [dfa.residual_of(word)], word


def test_syntactic_monoid_even_a():
    monoid = dfa_even_a().syntactic_monoid()
    assert monoid.size == 2 and monoid.elements == ("", "a")
    assert monoid.multiply("a", "a") == "" and monoid.identity == ""
    assert monoid.is_commutative() and monoid.is_aperiodic() is False
    assert monoid.idempotents() == {""}
    assert monoid.accepting_elements() == {""}
    assert monoid.zero() is None
    assert "ε" in monoid.to_text()


def test_syntactic_monoid_aperiodic_and_zero():
    # Mots qui contiennent ab : langage sans étoile, avec élément absorbant.
    dfa = Regex.parse("(a|b)*ab(a|b)*").brzozowski_automaton()
    monoid = dfa.syntactic_monoid()
    assert monoid.is_aperiodic()
    assert monoid.zero() is not None and monoid.element_of("ab") == monoid.zero()
    assert not monoid.is_commutative()
    assert monoid.element_of("aab") == monoid.element_of("bab")


def test_monoid_is_a_monoid():
    monoid = dfa_mult3_a().syntactic_monoid()
    elements = monoid.elements
    for x in elements:
        assert monoid.multiply("", x) == x == monoid.multiply(x, "")
        for y in elements:
            for z in elements:
                assert monoid.multiply(monoid.multiply(x, y), z) == monoid.multiply(x, monoid.multiply(y, z))
    with pytest.raises(ValueError):
        monoid.element_of("c")


def test_arden_lemma():
    a, b = Regex.parse("a"), Regex.parse("b")
    assert arden_lemma(a, b) == Regex.parse("a*b")
    assert arden_lemma(EMPTY, b) == b
    assert arden_lemma(a, EPSILON) == Regex.parse("a*")


# --- Morphismes --------------------------------------------------------
def test_morphism_basics():
    h = Morphism({"a": "01", "b": ""})
    assert h.apply("abab") == "0101" and h("") == ""
    assert h.source_alphabet == {"a", "b"} and h.target_alphabet == {"0", "1"}
    assert not h.is_epsilon_free()
    g = Morphism({"0": "x", "1": "yy"})
    assert g.compose(h).apply("a") == "xyy"
    assert g.compose(h) == Morphism({"a": "xyy", "b": ""})
    with pytest.raises(ValueError):
        h.apply("c")
    with pytest.raises(ValueError):
        Morphism({})


def test_morphism_image():
    h = Morphism({"a": "01", "b": ""})
    image = h.image(nfa_ends_with_ab())
    for word in all_words(SIGMA, 6):
        if nfa_ends_with_ab().accepts_word(word):
            assert image.accepts_word(h.apply(word))
    assert image.accepts_word("01") and not image.accepts_word("0")
    assert image.input_symbols == {"0", "1"}


def test_morphism_image_is_exactly_image():
    h = Morphism({"a": "xy", "b": "z"})
    dfa = dfa_even_a()
    image = h.image(dfa)
    for word in all_words({"x", "y", "z"}, 5):
        expected = any(
            h.apply(w) == word and dfa.accepts_word(w) for w in all_words(SIGMA, 5)
        )
        assert image.accepts_word(word) == expected, word


def test_morphism_inverse_image():
    h = Morphism({"a": "01", "b": "0"})
    dfa = Regex.parse("(01|0)*1").brzozowski_automaton({"0", "1"})
    inverse = h.inverse_image(dfa)
    assert inverse.input_symbols == {"a", "b"}
    for word in all_words(SIGMA, 6):
        assert inverse.accepts_word(word) == dfa.accepts_word(h.apply(word)), word


def test_morphism_errors():
    with pytest.raises(ValueError):
        Morphism({"a": "x"}).image(dfa_even_a())  # 'b' n'a pas d'image
    with pytest.raises(ValueError):
        Morphism({"a": "z", "b": "a"}).inverse_image(dfa_even_a())

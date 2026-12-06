"""Mixin d'opérations sur les langages : union, intersection, différence,
concaténation, étoile de Kleene, quotients par un mot.

Les noms commencent par ``language_`` pour ne pas masquer ceux de
automata-lib (``union``, ``intersection``, ``concatenate``...). Les deux
opérandes doivent avoir le même alphabet. Un opérande peut être un DFA/NFA
quelconque de automata-lib. Chaque méthode retourne un nouvel automate.

Références : Hopcroft, Motwani & Ullman, chapitres 2, 3 et 4.
"""

from __future__ import annotations

from typing import Any, Sequence

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from .operations import fresh_state


def as_extended(automaton):
    """Retourne ``automaton`` avec les méthodes d'extension.

    Un ``ExtendedDFA``/``ExtendedNFA`` est renvoyé tel quel ; un ``DFA`` ou
    ``NFA`` de automata-lib est converti (nouvel objet).
    """
    from ..dfa import ExtendedDFA  # imports tardifs : évitent un import circulaire
    from ..nfa import ExtendedNFA

    if hasattr(automaton, "_moves_dict"):
        return automaton
    if isinstance(automaton, DFA):
        return ExtendedDFA.from_dfa(automaton)
    if isinstance(automaton, NFA):
        return ExtendedNFA.from_nfa(automaton)
    raise TypeError(f"Automate non supporté : {type(automaton)!r}")


def same_alphabet(left, right) -> None:
    """Lève ``ValueError`` si les alphabets diffèrent."""
    if left.input_symbols != right.input_symbols:
        raise ValueError(
            "Les deux automates doivent avoir le même alphabet "
            f"({sorted(left.input_symbols)} != {sorted(right.input_symbols)})."
        )


def tagged(automaton, tag):
    """Copie les transitions en étiquetant chaque état ``q`` par ``(tag, q)``.

    Permet de réunir deux automates sans collision de noms d'états.
    Retourne ``(transitions, état initial, états finaux)``.
    """
    moves = {
        (tag, q): {a: {(tag, p) for p in targets} for a, targets in row.items()}
        for q, row in automaton._moves_dict().items()
    }
    start = (tag, automaton._start())
    finals = {(tag, q) for q in automaton._finals()}
    return moves, start, finals


def make_nfa(alphabet, moves, start, finals):
    """Construit un ``ExtendedNFA`` à partir d'une table de transitions."""
    from ..nfa import ExtendedNFA

    return ExtendedNFA(
        states=frozenset(moves),
        input_symbols=alphabet,
        transitions={
            q: {a: frozenset(t) for a, t in row.items() if t}
            for q, row in moves.items()
        },
        initial_state=start,
        final_states=frozenset(finals),
    )


class LanguageMixin:
    """Opérations ensemblistes et rationnelles sur les langages reconnus."""

    # ------------------------------------------------------------------
    # 42-44. Union, intersection, différence
    # ------------------------------------------------------------------
    def language_union(self, other):
        """Construit un automate pour ``L(self) ∪ L(other)``.

        - Deux DFA : produit cartésien (résultat : ``ExtendedDFA``).
        - Sinon : nouvel état initial avec deux ε-transitions vers les états
          initiaux des opérandes (résultat : ``ExtendedNFA``).

        Lève ``ValueError`` si les alphabets diffèrent.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|) pour le produit, O(|Q1| + |Q2|) sinon.
        """
        self._require_simple()
        other = as_extended(other)
        same_alphabet(self, other)
        if isinstance(self, DFA) and isinstance(other, DFA):
            return self.product(other, "or")
        moves_a, start_a, finals_a = tagged(self, 0)
        moves_b, start_b, finals_b = tagged(other, 1)
        start = fresh_state("init", set())
        moves = {**moves_a, **moves_b, start: {"": {start_a, start_b}}}
        return make_nfa(self.input_symbols, moves, start, finals_a | finals_b)

    def language_intersection(self, other):
        """Construit un DFA pour ``L(self) ∩ L(other)`` (produit cartésien).

        Un NFA est d'abord déterminisé.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|) pour deux DFA (exponentiel si un NFA intervient).
        """
        return self.determinize().product(as_extended(other).determinize(), "and")

    def language_difference(self, other):
        """Construit un DFA pour ``L(self) \\ L(other)``.

        Intersection avec le complément ; un NFA est d'abord déterminisé.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|) pour deux DFA (exponentiel si un NFA intervient).
        """
        return self.determinize().product(as_extended(other).determinize(), "diff")

    # ------------------------------------------------------------------
    # 45. Concaténation
    # ------------------------------------------------------------------
    def language_concatenation(self, other):
        """Construit un NFA pour ``L(self) · L(other)``.

        Des ε-transitions relient chaque état final de ``self`` à l'état
        initial de ``other``. Les états sont étiquetés ``(0, q)`` et
        ``(1, q)``.

        Complexité
        ----------
        O(|Q1| + |Q2| + |E1| + |E2|)
        """
        self._require_simple()
        other = as_extended(other)
        same_alphabet(self, other)
        moves_a, start_a, finals_a = tagged(self, 0)
        moves_b, start_b, finals_b = tagged(other, 1)
        moves = {**moves_a, **moves_b}
        for final in finals_a:
            moves[final].setdefault("", set()).add(start_b)
        return make_nfa(self.input_symbols, moves, start_a, finals_b)

    # ------------------------------------------------------------------
    # 46. Étoile de Kleene
    # ------------------------------------------------------------------
    def language_star(self):
        """Construit un NFA pour ``L(self)*``.

        Un nouvel état, à la fois initial et final (il accepte le mot vide),
        mène à l'ancien état initial par une ε-transition ; chaque ancien
        état final y revient par une ε-transition.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        self._require_simple()
        moves, start, finals = tagged(self, 0)
        new_start = fresh_state("init", set())
        moves[new_start] = {"": {start}}
        for final in finals:
            moves[final].setdefault("", set()).add(new_start)
        return make_nfa(self.input_symbols, moves, new_start, {new_start})

    # ------------------------------------------------------------------
    # 47. Quotient à gauche par un mot
    # ------------------------------------------------------------------
    def left_quotient_by_word(self, word: Sequence[Any]):
        """Construit l'automate de ``u⁻¹L = {w | u·w ∈ L}``.

        On lit ``u`` depuis l'état initial : les états atteints deviennent
        les nouveaux états initiaux. Pour un DFA, le résultat est un DFA
        restreint aux états accessibles (langage vide si la lecture bloque).
        Pour un NFA, un nouvel état initial est relié par ε aux états
        atteints.

        Lève ``ValueError`` si ``word`` contient un symbole hors alphabet.

        Complexité
        ----------
        O(|word| * (|Q| + |E|))
        """
        self._require_simple()
        reached = self._read_from([self._start()], word)
        moves = self._moves_dict()
        if isinstance(self, DFA):
            if not reached:
                start = self._start()
                return self._build({start}, {start: {}}, start, set())
            (new_start,) = tuple(reached)
            built = self._build(self.states, moves, new_start, self._finals())
            return built.induced_subautomaton(built.accessible_states())
        new_start = fresh_state("init", self.states)
        moves[new_start] = {"": set(reached)} if reached else {}
        return self._build(
            set(self.states) | {new_start}, moves, new_start, self._finals()
        )

    # ------------------------------------------------------------------
    # 48. Quotient à droite par un mot
    # ------------------------------------------------------------------
    def right_quotient_by_word(self, word: Sequence[Any]):
        """Construit l'automate de ``L u⁻¹ = {w | w·u ∈ L}``.

        Mêmes états et mêmes transitions ; un état devient final si la
        lecture de ``u`` depuis cet état atteint un état final.

        Lève ``ValueError`` si ``word`` contient un symbole hors alphabet.

        Complexité
        ----------
        O(|Q| * |word| * (|Q| + |E|))
        """
        self._require_simple()
        finals = self._finals()
        new_finals = {q for q in self.states if self._read_from([q], word) & finals}
        return self._build(self.states, self._moves_dict(), self._start(), new_finals)

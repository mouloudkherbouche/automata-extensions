"""Mixin « structure du langage » : grammaire, classes de Myhill-Nerode,
automate résiduel, monoïde syntaxique.

Tout repose sur le DFA minimal complet de ``L(self)`` : ses états sont en
bijection avec les classes de Myhill-Nerode, c'est-à-dire avec les résiduels
``u⁻¹L = {v | uv ∈ L}`` (théorème de Myhill-Nerode).
"""

from __future__ import annotations

from collections import deque
from typing import Dict, Tuple

from ...regex import Regex
from .operations import fresh_state

EMPTY_WORD_NAME = "ε"


def variable_names(states) -> Dict[object, str]:
    """Noms de variables : ``S`` pour le premier état (initial), puis
    ``A, B, C...`` (sans ``S``), puis ``X26, X27...``.

    ``states`` : liste ordonnée, état initial en tête.
    """
    letters = [c for c in "ABCDEFGHIJKLMNOPQRTUVWXYZ"]
    names: Dict[object, str] = {}
    for index, state in enumerate(states):
        if index == 0:
            names[state] = "S"
        elif index - 1 < len(letters):
            names[state] = letters[index - 1]
        else:
            names[state] = f"X{index}"
    return names


class StructureMixin:
    """Grammaire, Myhill-Nerode, résiduels et monoïde syntaxique."""

    # ------------------------------------------------------------------
    # 55. Automate -> grammaire régulière
    # ------------------------------------------------------------------
    def to_grammar(self):
        """Grammaire linéaire à droite équivalente (``RegularGrammar``).

        Une variable par état : ``q -a-> p`` donne ``Q → aP`` (ou ``Q → P``
        pour une ε-transition) et chaque état final ``q`` donne ``Q → ε``.
        La variable de départ est ``S``.

        Complexité : O(|Q| + |δ|).
        """
        from ...grammar import RegularGrammar

        self._require_simple()
        others = [q for q in self._ordered_states() if q != self._start()]
        names = variable_names([self._start()] + others)
        productions: Dict[str, list] = {name: [] for name in names.values()}
        for src, symbol, dst in self._edges():
            productions[names[src]].append((symbol, names[dst]))
        for final in self._finals():
            productions[names[final]].append(("", None))
        return RegularGrammar(productions, "S", terminals=self.input_symbols)

    # ------------------------------------------------------------------
    # 58-59. Myhill-Nerode et automate résiduel
    # ------------------------------------------------------------------
    def residual_automaton(self):
        """Automate des résiduels : DFA minimal complet dont chaque état est
        nommé par le plus court mot ``u`` qui l'atteint (``ε`` pour le mot
        vide) ; l'état ``u`` représente le résiduel ``u⁻¹L``.

        Les mots sont comparés par longueur puis ordre alphabétique. Un état
        est final si son résiduel contient ``ε``.

        Complexité : O(|Q|² × |Σ|) (minimisation).
        """
        minimal = self.determinize().minimize()
        symbols = sorted(minimal.input_symbols)
        word_of = {minimal.initial_state: ""}
        queue = deque([minimal.initial_state])
        while queue:
            state = queue.popleft()
            for a in symbols:
                nxt = minimal.transitions[state][a]
                if nxt not in word_of:
                    word_of[nxt] = word_of[state] + a
                    queue.append(nxt)
        name = {q: (w or EMPTY_WORD_NAME) for q, w in word_of.items()}
        moves = {
            name[q]: {a: {name[minimal.transitions[q][a]]} for a in symbols}
            for q in minimal.states
        }
        return minimal._build(
            set(name.values()),
            moves,
            name[minimal.initial_state],
            {name[q] for q in minimal.final_states},
        )

    def nerode_representatives(self) -> Tuple[str, ...]:
        """Plus courts représentants des classes de Myhill-Nerode, triés par
        longueur puis ordre alphabétique (le mot vide s'écrit ``""``).

        Complexité : O(|Q|² × |Σ|).
        """
        names = self.residual_automaton().states
        return tuple(sorted(("" if n == EMPTY_WORD_NAME else n for n in names), key=lambda w: (len(w), w)))

    def nerode_index(self) -> int:
        """Nombre de classes de Myhill-Nerode (indice de la congruence).

        Il est fini si et seulement si le langage est régulier ; c'est le
        nombre d'états du DFA minimal complet.

        Complexité : O(|Q|² × |Σ|).
        """
        return len(self.residual_automaton().states)

    def residual_of(self, word: str) -> str:
        """Représentant (plus court mot) de la classe de ``word`` : le
        résiduel ``word⁻¹L`` est celui de ce représentant.

        Complexité : O(|Q|² × |Σ| + |word|).
        """
        dfa = self.residual_automaton()
        state = dfa.initial_state
        for a in word:
            if a not in dfa.input_symbols:
                raise ValueError(f"Lettre inconnue : {a!r}")
            state = dfa.transitions[state][a]
        return "" if state == EMPTY_WORD_NAME else state

    def nerode_equivalent(self, u: str, v: str) -> bool:
        """Teste ``u ≡_L v`` : pour tout ``z``, ``uz ∈ L ⇔ vz ∈ L``.

        Complexité : O(|Q|² × |Σ| + |u| + |v|).
        """
        return self.residual_of(u) == self.residual_of(v)

    def nerode_classes(self) -> Dict[str, Regex]:
        """Classes de Myhill-Nerode sous forme d'expressions régulières.

        Retourne ``{représentant: expression}`` : l'expression décrit
        l'ensemble des mots ``w`` avec ``w ≡_L représentant``. Ces classes
        partitionnent ``Σ*``.

        Complexité : O(|Q|⁴) (une élimination d'états par classe).
        """
        dfa = self.residual_automaton()
        result: Dict[str, Regex] = {}
        for state in dfa.states:
            only = dfa._build(dfa.states, dfa._moves_dict(), dfa.initial_state, {state})
            word = "" if state == EMPTY_WORD_NAME else state
            result[word] = only.regex_by_state_elimination()
        return dict(sorted(result.items(), key=lambda kv: (len(kv[0]), kv[0])))

    # ------------------------------------------------------------------
    # 62. Monoïde syntaxique
    # ------------------------------------------------------------------
    def syntactic_monoid(self):
        """Monoïde syntaxique de ``L(self)`` (``SyntacticMonoid``).

        Construit comme monoïde de transition du DFA minimal complet.

        Complexité : O(taille du monoïde × |Q| × |Σ|), la taille pouvant
        atteindre ``|Q|^|Q|``.
        """
        from ...monoid import SyntacticMonoid

        return SyntacticMonoid(self.determinize().minimize())

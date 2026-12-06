"""``ExtendedDFA`` : DFA de automata-lib enrichi des algorithmes d'extension."""

from __future__ import annotations

from typing import Hashable, Iterable

from automata.fa.dfa import DFA

from .base import ExtendedFA

State = Hashable


class ExtendedDFA(ExtendedFA, DFA):
    """DFA étendu. Se construit exactement comme ``automata.fa.dfa.DFA``.

    Pour manipuler un automate partiel (transitions manquantes), passer
    ``allow_partial=True`` au constructeur.
    """

    @classmethod
    def from_dfa(cls, dfa: DFA) -> "ExtendedDFA":
        """Convertit un ``DFA`` quelconque de automata-lib en ``ExtendedDFA``.

        Paramètres
        ----------
        dfa : un ``automata.fa.dfa.DFA`` (complet ou partiel).

        Retourne
        --------
        ExtendedDFA
            Un nouvel automate identique, qui dispose des méthodes
            d'extension. ``dfa`` n'est pas modifié.
        """
        return cls(
            states=dfa.states,
            input_symbols=dfa.input_symbols,
            transitions=dfa.transitions,
            initial_state=dfa.initial_state,
            final_states=dfa.final_states,
            allow_partial=True,
        )

    def _build(self, states, moves, initial_state, final_states) -> "ExtendedDFA":
        """Construit un DFA (éventuellement partiel) à partir d'une table
        ``état -> symbole -> {cibles}`` ayant au plus une cible par symbole."""
        transitions = {}
        for q in states:
            row = {}
            for symbol, targets in moves.get(q, {}).items():
                if not targets:
                    continue
                if symbol == "" or len(targets) != 1:
                    raise ValueError(
                        "Un DFA n'a ni transition epsilon ni transition multiple."
                    )
                row[symbol] = next(iter(targets))
            transitions[q] = row
        return ExtendedDFA(
            states=frozenset(states),
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=initial_state,
            final_states=frozenset(final_states),
            allow_partial=True,
        )

    def _restrict(self, keep: Iterable[State]) -> "ExtendedDFA":
        """Sous-automate induit par ``keep`` (peut être partiel)."""
        keep = frozenset(keep)
        transitions = {
            q: {a: p for a, p in self.transitions.get(q, {}).items() if p in keep}
            for q in keep
        }
        return ExtendedDFA(
            states=keep,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=self.final_states & keep,
            allow_partial=True,
        )

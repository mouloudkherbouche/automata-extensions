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

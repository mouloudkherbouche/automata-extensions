"""``ExtendedNFA`` : NFA de automata-lib enrichi des algorithmes d'extension."""

from __future__ import annotations

from typing import Hashable, Iterable

from automata.fa.nfa import NFA

from .base import ExtendedFA

State = Hashable


class ExtendedNFA(ExtendedFA, NFA):
    """NFA étendu. Se construit exactement comme ``automata.fa.nfa.NFA``.

    Les transitions ε sont notées avec la chaîne vide ``''``.
    """

    def _restrict(self, keep: Iterable[State]) -> "ExtendedNFA":
        """Sous-automate induit par ``keep``."""
        keep = frozenset(keep)
        transitions = {}
        for q in keep:
            row = {}
            for symbol, targets in self.transitions.get(q, {}).items():
                kept = frozenset(p for p in targets if p in keep)
                if kept:
                    row[symbol] = kept
            transitions[q] = row
        return ExtendedNFA(
            states=keep,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=self.final_states & keep,
        )

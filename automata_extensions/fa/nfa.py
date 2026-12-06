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

    @classmethod
    def from_nfa(cls, nfa: NFA) -> "ExtendedNFA":
        """Convertit un ``NFA`` quelconque de automata-lib en ``ExtendedNFA``.

        Paramètres
        ----------
        nfa : un ``automata.fa.nfa.NFA``.

        Retourne
        --------
        ExtendedNFA
            Un nouvel automate identique, qui dispose des méthodes
            d'extension. ``nfa`` n'est pas modifié.
        """
        return cls(
            states=nfa.states,
            input_symbols=nfa.input_symbols,
            transitions=nfa.transitions,
            initial_state=nfa.initial_state,
            final_states=nfa.final_states,
        )

    def _build(self, states, moves, initial_state, final_states) -> "ExtendedNFA":
        """Construit un NFA à partir d'une table ``état -> symbole -> {cibles}``."""
        transitions = {
            q: {
                symbol: frozenset(targets)
                for symbol, targets in moves.get(q, {}).items()
                if targets
            }
            for q in states
        }
        return ExtendedNFA(
            states=frozenset(states),
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=initial_state,
            final_states=frozenset(final_states),
        )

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

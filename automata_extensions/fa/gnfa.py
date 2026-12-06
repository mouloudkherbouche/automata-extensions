"""``ExtendedGNFA`` : GNFA de automata-lib enrichi des algorithmes d'extension."""

from __future__ import annotations

from typing import Hashable, Iterable

from automata.fa.gnfa import GNFA

from .base import ExtendedFA

State = Hashable


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA étendu. Les algorithmes d'analyse en lecture seule fonctionnent
    (accessibilité, cycles, composantes...). Les transformations qui
    reconstruisent un automate (``trim``, ``induced_subautomaton``) ne sont
    pas supportées pour un GNFA : sa structure impose un état initial et un
    état final uniques et des transitions totales.
    """

    def _build(self, states, moves, initial_state, final_states):
        """Non supporté pour un GNFA."""
        raise NotImplementedError(
            "La construction d'un GNFA à partir d'une table de transitions "
            "n'est pas supportée."
        )

    def _restrict(self, keep: Iterable[State]) -> "ExtendedGNFA":
        """Non supporté pour un GNFA."""
        raise NotImplementedError(
            "La restriction à un sous-ensemble d'états n'est pas supportée "
            "pour un GNFA (état initial/final uniques, transitions totales)."
        )

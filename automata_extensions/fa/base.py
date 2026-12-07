"""Classe de base ``ExtendedFA`` : socle commun aux automates finis étendus.

``ExtendedFA`` réunit les mixins et fournit une *vue en graphe* de n'importe
quel automate fini (DFA, NFA, GNFA). Les algorithmes écrits dans les mixins
n'utilisent que cette vue (états, arêtes, état initial, états finaux) : ils
sont donc écrits une seule fois et fonctionnent pour les trois types.
"""

from __future__ import annotations

from typing import Any, Dict, FrozenSet, Hashable, Iterable, List, Tuple

from automata.fa.dfa import DFA
from automata.fa.fa import FA
from automata.fa.gnfa import GNFA
from automata.fa.nfa import NFA

from .mixins.analyse import AnalyseMixin
from .mixins.conversions import ConversionMixin
from .mixins.expressions import ExpressionMixin
from .mixins.langages import LanguageMixin
from .mixins.minimisation import MinimisationMixin
from .mixins.operations import OperationsMixin
from .mixins.relations import RelationsMixin
from .mixins.simulation import SimulationMixin
from .mixins.structure import StructureMixin
from .mixins.visualisation import VisualisationMixin

State = Hashable
Edge = Tuple[Any, Any, Any]  # (état source, symbole ou étiquette, état cible)
Moves = Dict[Any, Dict[Any, set]]  # état -> symbole -> ensemble d'états


class ExtendedFA(
    AnalyseMixin,
    SimulationMixin,
    OperationsMixin,
    RelationsMixin,
    ConversionMixin,
    MinimisationMixin,
    LanguageMixin,
    ExpressionMixin,
    StructureMixin,
    VisualisationMixin,
    FA,
):
    """Automate fini étendu (classe intermédiaire commune).

    Cette classe n'est pas instanciée directement : on utilise
    ``ExtendedDFA``, ``ExtendedNFA`` ou ``ExtendedGNFA``.

    Les méthodes préfixées par ``_`` forment la vue en graphe utilisée par
    les mixins. Aucune méthode ne modifie ``self`` : les automates sont
    immuables et toute transformation retourne un nouvel automate.
    """

    # ------------------------------------------------------------------
    # Vue en graphe (indépendante du type d'automate)
    # ------------------------------------------------------------------
    def _start(self) -> State:
        """Retourne l'état initial."""
        return self.initial_state

    def _finals(self) -> FrozenSet[State]:
        """Retourne l'ensemble des états finaux (un seul pour un GNFA)."""
        if isinstance(self, GNFA):
            return frozenset({self.final_state})
        return frozenset(self.final_states)

    def _edges(self) -> List[Edge]:
        """Retourne la liste des arêtes ``(source, symbole, cible)``.

        - DFA : ``transitions[q][a] = p``.
        - NFA : ``transitions[q][a] = {p1, p2, ...}`` (``''`` désigne ε).
        - GNFA : ``transitions[q][p] = expression régulière`` (``None`` si
          aucune transition).
        """
        edges: List[Edge] = []
        if isinstance(self, GNFA):
            for src, row in self.transitions.items():
                for dst, label in row.items():
                    if label is not None:
                        edges.append((src, label, dst))
        elif isinstance(self, NFA):
            for src, row in self.transitions.items():
                for symbol, targets in row.items():
                    for dst in targets:
                        edges.append((src, symbol, dst))
        elif isinstance(self, DFA):
            for src, row in self.transitions.items():
                for symbol, dst in row.items():
                    edges.append((src, symbol, dst))
        else:  # pragma: no cover - type d'automate inconnu
            raise TypeError(f"Type d'automate non supporté : {type(self)!r}")
        return edges

    def _ordered_states(self) -> List[State]:
        """États triés de façon déterministe (pour des résultats stables)."""
        return sorted(self.states, key=repr)

    def _adjacency(self) -> Dict[State, Tuple[State, ...]]:
        """Liste d'adjacence : ``état -> successeurs`` (tous symboles)."""
        graph: Dict[State, set] = {q: set() for q in self.states}
        for src, _, dst in self._edges():
            graph[src].add(dst)
        return {q: tuple(sorted(s, key=repr)) for q, s in graph.items()}

    def _reverse_adjacency(self) -> Dict[State, Tuple[State, ...]]:
        """Liste d'adjacence du graphe renversé : ``état -> prédécesseurs``."""
        graph: Dict[State, set] = {q: set() for q in self.states}
        for src, _, dst in self._edges():
            graph[dst].add(src)
        return {q: tuple(sorted(s, key=repr)) for q, s in graph.items()}

    def _moves_dict(self) -> Moves:
        """Table de transitions uniforme : ``état -> symbole -> {cibles}``.

        Même forme pour un DFA et un NFA (ε noté ``''``). Chaque état de
        l'automate est une clé. Les dictionnaires renvoyés sont des copies
        modifiables, indépendantes de l'automate.
        """
        moves: Moves = {q: {} for q in self.states}
        for src, symbol, dst in self._edges():
            moves[src].setdefault(symbol, set()).add(dst)
        return moves

    def _require_simple(self) -> None:
        """Lève ``NotImplementedError`` pour un GNFA (étiquettes = regex)."""
        if isinstance(self, GNFA):
            raise NotImplementedError(
                "Cette opération n'est pas supportée pour un GNFA : ses "
                "transitions sont étiquetées par des expressions régulières."
            )

    # ------------------------------------------------------------------
    # Points d'extension : reconstruction d'un automate de même type
    # ------------------------------------------------------------------
    def _build(
        self,
        states: Iterable[State],
        moves: Moves,
        initial_state: State,
        final_states: Iterable[State],
    ) -> "ExtendedFA":
        """Construit un automate de même type et de même alphabet.

        ``moves`` est une table ``état -> symbole -> {cibles}``. Implémentée
        dans ``ExtendedDFA`` (au plus une cible par symbole) et
        ``ExtendedNFA``.
        """
        raise NotImplementedError

    def _restrict(self, keep: Iterable[State]) -> "ExtendedFA":
        """Construit le sous-automate induit par ``keep``.

        Implémentée dans ``ExtendedDFA``, ``ExtendedNFA`` et
        ``ExtendedGNFA`` car la construction dépend du type d'automate.
        """
        raise NotImplementedError

"""Mixin d'analyse : parcours, accessibilité, émondage, cycles, composantes.

Ce mixin ne définit ni ``__init__`` ni attribut : il ajoute seulement des
méthodes. Il suppose que la classe hôte fournit la vue en graphe de
``ExtendedFA`` (``_start``, ``_finals``, ``_edges``, ``_adjacency``,
``_reverse_adjacency``, ``_ordered_states``) et ``_restrict``.

Références : Hopcroft, Motwani & Ullman, *Introduction to Automata Theory,
Languages, and Computation* ; Cormen et al., *Introduction to Algorithms*.
"""

from __future__ import annotations

from collections import deque
from typing import FrozenSet, Hashable, Iterable, List, Optional, Tuple

State = Hashable


class AnalyseMixin:
    """Algorithmes d'analyse structurelle d'un automate fini."""

    # ------------------------------------------------------------------
    # Outils internes
    # ------------------------------------------------------------------
    def _check_state(self, state: State) -> None:
        """Lève ``ValueError`` si ``state`` n'est pas un état de l'automate."""
        if state not in self.states:
            raise ValueError(f"État inconnu : {state!r}")

    def _begin(self, start: Optional[State]) -> State:
        """Retourne ``start`` (validé) ou l'état initial s'il vaut ``None``."""
        if start is None:
            return self._start()
        self._check_state(start)
        return start

    # ------------------------------------------------------------------
    # 17-18. Successeurs, prédécesseurs, états atteignables depuis un état
    # ------------------------------------------------------------------
    def direct_successors(self, state: State) -> FrozenSet[State]:
        """Calcule les successeurs directs d'un état.

        Paramètres
        ----------
        state : état de l'automate.

        Retourne
        --------
        frozenset
            États ``p`` tels qu'une transition ``state -> p`` existe
            (transitions ε comprises).

        Complexité
        ----------
        O(|E|)
        """
        self._check_state(state)
        return frozenset(self._adjacency()[state])

    def direct_predecessors(self, state: State) -> FrozenSet[State]:
        """Calcule les prédécesseurs directs d'un état (parcours inverse).

        Paramètres
        ----------
        state : état de l'automate.

        Retourne
        --------
        frozenset
            États ``p`` tels qu'une transition ``p -> state`` existe.

        Complexité
        ----------
        O(|E|)
        """
        self._check_state(state)
        return frozenset(self._reverse_adjacency()[state])

    def reachable_from(self, state: State) -> FrozenSet[State]:
        """Calcule les états atteignables depuis ``state`` (BFS).

        ``state`` fait partie du résultat (chemin de longueur 0).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return frozenset(self.bfs_order(state))

    # ------------------------------------------------------------------
    # 1-2. Parcours en profondeur et en largeur
    # ------------------------------------------------------------------
    def dfs_recursive(self, start: Optional[State] = None) -> Tuple[State, ...]:
        """Parcours en profondeur (DFS) récursif.

        Paramètres
        ----------
        start : état de départ (par défaut l'état initial).

        Retourne
        --------
        tuple
            États dans l'ordre de première visite. Les successeurs sont
            explorés dans l'ordre trié, ce qui rend le résultat reproductible.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        graph = self._adjacency()
        begin = self._begin(start)
        order: List[State] = []
        seen = set()

        def visit(q: State) -> None:
            seen.add(q)
            order.append(q)
            for p in graph[q]:
                if p not in seen:
                    visit(p)

        visit(begin)
        return tuple(order)

    def dfs_iterative(self, start: Optional[State] = None) -> Tuple[State, ...]:
        """Parcours en profondeur (DFS) itératif, à l'aide d'une pile.

        Donne le même ordre que :meth:`dfs_recursive`.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        graph = self._adjacency()
        stack = [self._begin(start)]
        order: List[State] = []
        seen = set()
        while stack:
            q = stack.pop()
            if q in seen:
                continue
            seen.add(q)
            order.append(q)
            # On empile à l'envers pour explorer le plus petit en premier.
            for p in reversed(graph[q]):
                if p not in seen:
                    stack.append(p)
        return tuple(order)

    def bfs_order(self, start: Optional[State] = None) -> Tuple[State, ...]:
        """Parcours en largeur (BFS), à l'aide d'une file.

        Retourne
        --------
        tuple
            États dans l'ordre de découverte, niveau par niveau.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        graph = self._adjacency()
        begin = self._begin(start)
        queue = deque([begin])
        seen = {begin}
        order: List[State] = []
        while queue:
            q = queue.popleft()
            order.append(q)
            for p in graph[q]:
                if p not in seen:
                    seen.add(p)
                    queue.append(p)
        return tuple(order)

    # ------------------------------------------------------------------
    # 3-9. Accessibilité, coaccessibilité, états utiles, émondage
    # ------------------------------------------------------------------
    def accessible_states(self) -> FrozenSet[State]:
        """Calcule les états accessibles depuis l'état initial.

        Retourne
        --------
        frozenset
            États atteignables par au moins un chemin depuis l'état initial
            (l'état initial lui-même est accessible).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return self.reachable_from(self._start())

    def is_accessible_state(self, state: State) -> bool:
        """Teste si ``state`` est accessible (appartient à l'ensemble des
        états accessibles).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        self._check_state(state)
        return state in self.accessible_states()

    def coaccessible_states(self) -> FrozenSet[State]:
        """Calcule les états coaccessibles.

        Un état est coaccessible si un état final est atteignable depuis lui.
        Parcours du graphe renversé depuis les états finaux.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        reverse = self._reverse_adjacency()
        seen = set(self._finals())
        queue = deque(seen)
        while queue:
            q = queue.popleft()
            for p in reverse[q]:
                if p not in seen:
                    seen.add(p)
                    queue.append(p)
        return frozenset(seen)

    def is_coaccessible_state(self, state: State) -> bool:
        """Teste si ``state`` est coaccessible.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        self._check_state(state)
        return state in self.coaccessible_states()

    def useful_states(self) -> FrozenSet[State]:
        """Calcule les états utiles : accessibles et coaccessibles.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return self.accessible_states() & self.coaccessible_states()

    def trim(self):
        """Émonde l'automate : supprime les états non utiles.

        L'état initial est toujours conservé pour que l'automate reste
        valide (si le langage est vide, il ne reste que l'état initial).
        Le résultat peut être un automate partiel. ``self`` n'est pas modifié.

        Retourne
        --------
        Un nouvel automate du même type, reconnaissant le même langage.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        keep = self.useful_states() | {self._start()}
        return self._restrict(keep)

    def is_trim(self) -> bool:
        """Teste si l'automate est émondé (tous ses états sont utiles).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return self.useful_states() == frozenset(self.states)

    def induced_subautomaton(self, states: Iterable[State]):
        """Extrait le sous-automate induit par un ensemble d'états.

        Seules les transitions dont les deux extrémités sont dans
        ``states`` sont conservées.

        Paramètres
        ----------
        states : sous-ensemble des états, contenant l'état initial.

        Lève
        ----
        ValueError
            Si un état est inconnu ou si l'état initial est absent.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        keep = frozenset(states)
        for q in keep:
            self._check_state(q)
        if self._start() not in keep:
            raise ValueError("L'état initial doit appartenir au sous-automate.")
        return self._restrict(keep)

    # ------------------------------------------------------------------
    # 10. Composantes fortement connexes (Kosaraju, version itérative)
    # ------------------------------------------------------------------
    def strongly_connected_components(self) -> FrozenSet[FrozenSet[State]]:
        """Calcule les composantes fortement connexes (algorithme de Kosaraju).

        1. Un premier DFS sur le graphe donne l'ordre de fin de visite.
        2. Un second parcours du graphe renversé, dans l'ordre inverse de
           fin de visite, extrait une composante par racine.

        Retourne
        --------
        frozenset de frozenset
            Chaque composante est un ensemble d'états mutuellement
            atteignables.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        graph = self._adjacency()
        reverse = self._reverse_adjacency()

        finish: List[State] = []
        seen = set()
        for root in self._ordered_states():
            if root in seen:
                continue
            seen.add(root)
            stack = [(root, iter(graph[root]))]
            while stack:
                q, successors = stack[-1]
                for p in successors:
                    if p not in seen:
                        seen.add(p)
                        stack.append((p, iter(graph[p])))
                        break
                else:
                    finish.append(q)
                    stack.pop()

        components = []
        assigned = set()
        for root in reversed(finish):
            if root in assigned:
                continue
            assigned.add(root)
            component = set()
            stack2 = [root]
            while stack2:
                q = stack2.pop()
                component.add(q)
                for p in reverse[q]:
                    if p not in assigned:
                        assigned.add(p)
                        stack2.append(p)
            components.append(frozenset(component))
        return frozenset(components)

    # ------------------------------------------------------------------
    # 11-12. Détection de cycles
    # ------------------------------------------------------------------
    def _cycle_from_roots(self, roots: Iterable[State]) -> bool:
        """DFS à trois couleurs : un cycle existe s'il y a une arête de retour."""
        graph = self._adjacency()
        white, grey, black = 0, 1, 2
        color = {q: white for q in graph}
        for root in roots:
            if color[root] != white:
                continue
            color[root] = grey
            stack = [(root, iter(graph[root]))]
            while stack:
                q, successors = stack[-1]
                for p in successors:
                    if color[p] == grey:
                        return True  # arête de retour
                    if color[p] == white:
                        color[p] = grey
                        stack.append((p, iter(graph[p])))
                        break
                else:
                    color[q] = black
                    stack.pop()
        return False

    def has_cycle(self) -> bool:
        """Teste l'existence d'un cycle dans le graphe de l'automate.

        Un cycle est détecté par une arête de retour lors d'un DFS. Les
        cycles de transitions ε comptent comme des cycles du graphe.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return self._cycle_from_roots(self._ordered_states())

    def has_cycle_from(self, state: State) -> bool:
        """Teste l'existence d'un cycle accessible depuis ``state``.

        Le DFS est restreint au sous-graphe accessible depuis ``state``.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        self._check_state(state)
        return self._cycle_from_roots([state])

    # ------------------------------------------------------------------
    # 13-14. Langage vide, langage fini / infini
    # ------------------------------------------------------------------
    def is_empty(self) -> bool:
        """Décide si le langage reconnu est vide.

        Le langage est vide si et seulement si aucun état final n'est
        accessible depuis l'état initial.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return not (self.accessible_states() & self._finals())

    def is_infinite(self) -> bool:
        """Décide si le langage reconnu est infini.

        Le langage est infini si et seulement s'il existe un cycle qui est à
        la fois accessible et coaccessible et qui consomme au moins un
        symbole. Un cycle composé uniquement de transitions ε ne rend donc
        pas le langage infini.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        useful = self.useful_states()
        edges = self._edges()
        for component in self.strongly_connected_components():
            if not component <= useful:
                continue
            for src, symbol, dst in edges:
                if src in component and dst in component and symbol != "":
                    return True
        return False

    def is_finite(self) -> bool:
        """Décide si le langage reconnu est fini (négation de ``is_infinite``).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return not self.is_infinite()

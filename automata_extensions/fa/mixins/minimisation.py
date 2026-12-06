"""Mixin de minimisation : états distinguables, classes de Myhill–Nerode,
minimisation, langages préfixe-clos.

Ces algorithmes travaillent sur des DFA ; pour un NFA, appeler d'abord
``determinize()``. Un DFA partiel est complété (état puits) avant l'analyse.

Références : Hopcroft, Motwani & Ullman, chapitre 4 (remplissage de table,
équivalence d'états) ; Moore (raffinement de partition).
"""

from __future__ import annotations

from collections import deque
from typing import Dict, FrozenSet, Hashable

from automata.fa.dfa import DFA

State = Hashable


class MinimisationMixin:
    """Distinguabilité, équivalence et minimisation d'un DFA."""

    def _complete_dfa(self):
        """Retourne le DFA complété ; refuse un NFA."""
        if not isinstance(self, DFA):
            raise NotImplementedError(
                "Cet algorithme est disponible pour les DFA. Pour un NFA, "
                "appelez d'abord determinize()."
            )
        return self.complete()

    # ------------------------------------------------------------------
    # 29. États distinguables (remplissage de table)
    # ------------------------------------------------------------------
    def distinguishable_pairs(self) -> FrozenSet[FrozenSet[State]]:
        """Calcule les paires d'états distinguables (remplissage de table).

        Une paire ``{p, q}`` est marquée dès qu'un seul des deux états est
        final, puis, jusqu'à stabilité, dès qu'un symbole ``a`` mène à une
        paire déjà marquée. L'automate est complété avant le calcul : le
        puits éventuel (``sink``) peut donc apparaître dans les paires.

        Retourne
        --------
        frozenset de frozenset
            Les paires ``{p, q}`` (``p != q``) distinguables.

        Complexité
        ----------
        O(|Q|^4 * |Σ|) au pire (version pédagogique).
        """
        dfa = self._complete_dfa()
        states = sorted(dfa.states, key=repr)
        symbols = sorted(dfa.input_symbols, key=repr)
        finals = dfa.final_states
        marked = set()
        for i, p in enumerate(states):
            for q in states[i + 1 :]:
                if (p in finals) != (q in finals):
                    marked.add(frozenset({p, q}))
        changed = True
        while changed:
            changed = False
            for i, p in enumerate(states):
                for q in states[i + 1 :]:
                    pair = frozenset({p, q})
                    if pair in marked:
                        continue
                    for symbol in symbols:
                        next_p = dfa.transitions[p][symbol]
                        next_q = dfa.transitions[q][symbol]
                        if next_p != next_q and frozenset({next_p, next_q}) in marked:
                            marked.add(pair)
                            changed = True
                            break
        return frozenset(marked)

    # ------------------------------------------------------------------
    # 30. Classes d'équivalence de Myhill–Nerode (raffinement de partition)
    # ------------------------------------------------------------------
    def equivalence_classes(self) -> FrozenSet[FrozenSet[State]]:
        """Calcule la partition des états en classes d'équivalence.

        Deux états sont équivalents si aucun mot ne les distingue. Algorithme
        de Moore : on part de la partition {finals, non finals} que l'on
        raffine (deux états restent ensemble s'ils vont dans les mêmes
        classes pour chaque symbole) jusqu'à obtenir une partition stable.
        L'automate est complété avant le calcul (le puits peut apparaître).

        Retourne
        --------
        frozenset de frozenset
            Les classes d'équivalence (une partition de l'ensemble d'états).

        Complexité
        ----------
        O(|Q|^2 * |Σ|)
        """
        dfa = self._complete_dfa()
        states = sorted(dfa.states, key=repr)
        symbols = sorted(dfa.input_symbols, key=repr)
        block: Dict[State, int] = {q: int(q in dfa.final_states) for q in states}
        while True:
            ids: Dict = {}
            refined = {}
            for q in states:
                signature = (
                    block[q],
                    tuple(block[dfa.transitions[q][a]] for a in symbols),
                )
                refined[q] = ids.setdefault(signature, len(ids))
            if len(ids) == len(set(block.values())):
                break  # aucune classe n'a été coupée : partition stable
            block = refined
        groups: Dict[int, set] = {}
        for q, b in refined.items():
            groups.setdefault(b, set()).add(q)
        return frozenset(frozenset(g) for g in groups.values())

    # ------------------------------------------------------------------
    # 31. Test de minimalité
    # ------------------------------------------------------------------
    def is_minimal(self) -> bool:
        """Teste si le DFA est minimal.

        Un DFA est minimal si tous ses états sont accessibles et si chaque
        classe d'équivalence ne contient qu'un seul état. Un DFA partiel est
        examiné après complétion.

        Complexité
        ----------
        O(|Q|^2 * |Σ|)
        """
        dfa = self._complete_dfa()
        if dfa.accessible_states() != dfa.states:
            return False
        return all(len(c) == 1 for c in dfa.equivalence_classes())

    # ------------------------------------------------------------------
    # 32. Minimisation
    # ------------------------------------------------------------------
    def minimize(self, rename: bool = True):
        """Construit le DFA minimal complet équivalent.

        1. complétion (puits) ; 2. suppression des états inaccessibles ;
        3. fusion des états équivalents (classes de :meth:`equivalence_classes`).

        Paramètres
        ----------
        rename : si vrai, les états sont nommés ``q0, q1, ...`` ; sinon ce
            sont les classes d'équivalence (``frozenset`` d'anciens états).

        Retourne
        --------
        ExtendedDFA
            Un DFA complet minimal, reconnaissant le même langage.

        Complexité
        ----------
        O(|Q|^2 * |Σ|)
        """
        dfa = self._complete_dfa()
        dfa = dfa.induced_subautomaton(dfa.accessible_states())
        classes = dfa.equivalence_classes()
        class_of = {q: c for c in classes for q in c}
        moves = {}
        for c in classes:
            representative = min(c, key=repr)
            moves[c] = {
                a: {class_of[dfa.transitions[representative][a]]}
                for a in dfa.input_symbols
            }
        finals = {c for c in classes if c & dfa.final_states}
        minimal = dfa._build(set(classes), moves, class_of[dfa.initial_state], finals)
        return minimal.relabeled() if rename else minimal

    # ------------------------------------------------------------------
    # 27. Langage préfixe-clos
    # ------------------------------------------------------------------
    def is_prefix_closed(self) -> bool:
        """Teste si le langage reconnu est préfixe-clos (DFA).

        Un langage est préfixe-clos si tout préfixe d'un mot du langage
        appartient au langage. Pour un DFA, c'est équivalent à : tous les
        états utiles sont finals (le langage vide est préfixe-clos).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        if not isinstance(self, DFA):
            raise NotImplementedError(
                "Disponible pour les DFA. Pour un NFA, appelez d'abord determinize()."
            )
        return self.useful_states() <= self.final_states

    # ------------------------------------------------------------------
    # 28. Plus grand sous-langage préfixe-clos
    # ------------------------------------------------------------------
    def largest_prefix_closed_sublanguage(self):
        """Construit l'automate du plus grand sous-langage préfixe-clos (DFA).

        On garde les mots dont *tous* les préfixes sont dans le langage :
        on parcourt l'automate depuis l'état initial en ne traversant que
        des états finals, et on supprime les transitions qui en sortent. Si
        l'état initial n'est pas final, le résultat est le langage vide.

        Retourne
        --------
        ExtendedDFA
            Un DFA partiel dont tous les états sont finals (sauf s'il
            reconnaît le langage vide).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        if not isinstance(self, DFA):
            raise NotImplementedError(
                "Disponible pour les DFA. Pour un NFA, appelez d'abord determinize()."
            )
        start = self.initial_state
        if start not in self.final_states:
            return self._restrict({start})
        graph = self._adjacency()
        keep = {start}
        queue = deque([start])
        while queue:
            q = queue.popleft()
            for p in graph[q]:
                if p in self.final_states and p not in keep:
                    keep.add(p)
                    queue.append(p)
        return self._restrict(keep)

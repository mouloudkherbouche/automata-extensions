"""Mixin de relations entre automates : inclusion, égalité, isomorphisme.

Les relations de langages sont décidées sur l'automate produit, construit
paresseusement : on cherche une paire d'états accessible qui viole la
propriété. Disponible pour les DFA (un NFA doit être déterminisé).

Références : Hopcroft, Motwani & Ullman, chapitre 4.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Dict, Optional, Tuple

from .operations import deterministic_pair, explore_product, format_word


def find_pair(left, right, bad: Callable[[bool, bool], bool]):
    """Cherche (BFS) la première paire accessible vérifiant ``bad``.

    Retourne ``(a, b, paire, parent)`` ou ``None`` si aucune paire ne
    convient. Comme le parcours est en largeur, le mot reconstruit à partir
    de ``parent`` est un plus court mot.
    """
    a, b = deterministic_pair(left, right)
    _, order, _, parent = explore_product(a, b)
    for pair in order:
        if bad(pair[0] in a.final_states, pair[1] in b.final_states):
            return pair, parent
    return None


def word_to(pair, parent):
    """Reconstruit le mot qui mène de la paire initiale à ``pair``."""
    symbols = []
    while parent[pair] is not None:
        pair, symbol = parent[pair]
        symbols.append(symbol)
    symbols.reverse()
    return format_word(symbols)


class RelationsMixin:
    """Relations entre deux automates déterministes."""

    # ------------------------------------------------------------------
    # 24-25. Inclusion, égalité, disjonction de langages
    # ------------------------------------------------------------------
    def language_subset(self, other) -> bool:
        """Teste l'inclusion ``L(self) ⊆ L(other)``.

        ``L1 ⊆ L2`` si et seulement si ``L1 ∩ complément(L2)`` est vide :
        on cherche une paire accessible (final, non final).

        Paramètres
        ----------
        other : DFA de automata-lib (ou ``ExtendedDFA``), même alphabet.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|)
        """
        return find_pair(self, other, lambda in_a, in_b: in_a and not in_b) is None

    def language_equals(self, other) -> bool:
        """Teste l'égalité des langages (``L(self) = L(other)``).

        Les deux automates sont équivalents s'il n'existe aucune paire
        accessible dont un seul état est final.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|)
        """
        return find_pair(self, other, lambda in_a, in_b: in_a != in_b) is None

    def is_equivalent(self, other) -> bool:
        """Synonyme de :meth:`language_equals` (automates équivalents)."""
        return self.language_equals(other)

    def language_disjoint(self, other) -> bool:
        """Teste si ``L(self) ∩ L(other)`` est vide.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|)
        """
        return find_pair(self, other, lambda in_a, in_b: in_a and in_b) is None

    def distinguishing_word(self, other):
        """Retourne un plus court mot accepté par un seul des deux automates.

        Retourne
        --------
        str, tuple ou None
            ``None`` si les langages sont égaux ; sinon un mot (chaîne si
            les symboles sont des chaînes, sinon tuple). Le mot vide ``""``
            est un résultat possible : il faut donc comparer à ``None``.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|)
        """
        found = find_pair(self, other, lambda in_a, in_b: in_a != in_b)
        if found is None:
            return None
        pair, parent = found
        return word_to(pair, parent)

    # ------------------------------------------------------------------
    # 26. Isomorphisme
    # ------------------------------------------------------------------
    def isomorphism(self, other) -> Optional[Dict[Any, Any]]:
        """Cherche un isomorphisme (bijection d'états) de ``self`` vers ``other``.

        Un parcours simultané depuis les deux états initiaux associe les
        états un à un en suivant les mêmes symboles ; il échoue dès qu'une
        transition, un caractère final ou une association est incohérent.
        Seules les parties accessibles sont comparées : pour des automates
        accessibles (par exemple après ``trim``), c'est exactement
        l'isomorphisme.

        Paramètres
        ----------
        other : DFA de automata-lib (ou ``ExtendedDFA``), même alphabet.

        Retourne
        --------
        dict ou None
            Association ``état de self -> état de other``, ou ``None``.

        Complexité
        ----------
        O(|Q| * |Σ|)
        """
        from automata.fa.dfa import DFA

        if not isinstance(self, DFA) or not isinstance(other, DFA):
            raise NotImplementedError("L'isomorphisme est disponible pour les DFA.")
        if self.input_symbols != other.input_symbols:
            return None
        symbols = sorted(self.input_symbols, key=repr)
        mapping: Dict[Any, Any] = {self.initial_state: other.initial_state}
        used = {other.initial_state}
        queue = deque([self.initial_state])
        while queue:
            p = queue.popleft()
            q = mapping[p]
            if (p in self.final_states) != (q in other.final_states):
                return None
            for symbol in symbols:
                next_p = self.transitions.get(p, {}).get(symbol)
                next_q = other.transitions.get(q, {}).get(symbol)
                if next_p is None and next_q is None:
                    continue
                if next_p is None or next_q is None:
                    return None
                if next_p in mapping:
                    if mapping[next_p] != next_q:
                        return None
                else:
                    if next_q in used:
                        return None
                    mapping[next_p] = next_q
                    used.add(next_q)
                    queue.append(next_p)
        return mapping

    def is_isomorphic(self, other) -> bool:
        """Teste si les deux automates sont isomorphes (voir
        :meth:`isomorphism`).

        Complexité
        ----------
        O(|Q| * |Σ|)
        """
        return self.isomorphism(other) is not None

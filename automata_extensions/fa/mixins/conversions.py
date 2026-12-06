"""Mixin de conversions : déterminisation, suppression des ε-transitions,
renommage des états, langage universel.

Références : Hopcroft, Motwani & Ullman, chapitre 2 (construction des
sous-ensembles, ε-fermeture).
"""

from __future__ import annotations

from collections import deque
from typing import Dict, Hashable

from automata.fa.dfa import DFA

State = Hashable


class ConversionMixin:
    """Transformations qui conservent le langage reconnu."""

    # ------------------------------------------------------------------
    # 35. Déterminisation (construction des sous-ensembles)
    # ------------------------------------------------------------------
    def determinize(self):
        """Construit un DFA complet équivalent (construction des sous-ensembles).

        L'état initial est l'ε-fermeture de l'état initial. Un sous-ensemble
        est final s'il contient un état final. Seuls les sous-ensembles
        accessibles sont construits ; l'ensemble vide apparaît (comme état
        puits) s'il est atteint. Les états du résultat sont des
        ``frozenset`` : utiliser :meth:`relabeled` pour des noms lisibles.
        Pour un DFA, retourne une copie.

        Retourne
        --------
        ExtendedDFA
            Un DFA complet, équivalent à ``self``.

        Complexité
        ----------
        O(2^|Q| * |Σ|) au pire (exponentiel).
        """
        from ..dfa import ExtendedDFA  # import tardif : évite un import circulaire

        self._require_simple()
        if isinstance(self, DFA):
            return self._build(
                self.states, self._moves_dict(), self._start(), self._finals()
            )

        moves = self._moves_dict()
        symbols = sorted(self.input_symbols, key=repr)
        start = self.epsilon_closure([self._start()])
        order = [start]
        seen = {start}
        table: Dict = {}
        queue = deque([start])
        while queue:
            subset = queue.popleft()
            row = {}
            for symbol in symbols:
                reached = set()
                for q in subset:
                    reached |= moves[q].get(symbol, set())
                target = self.epsilon_closure(reached)
                row[symbol] = target
                if target not in seen:
                    seen.add(target)
                    order.append(target)
                    queue.append(target)
            table[subset] = row
        finals = {s for s in order if s & self._finals()}
        return ExtendedDFA(
            states=frozenset(order),
            input_symbols=self.input_symbols,
            transitions=table,
            initial_state=start,
            final_states=frozenset(finals),
        )

    def to_dfa(self):
        """Convertit en DFA (synonyme de :meth:`determinize`)."""
        return self.determinize()

    # ------------------------------------------------------------------
    # 37. Suppression des ε-transitions
    # ------------------------------------------------------------------
    def remove_epsilon_transitions(self):
        """Construit un NFA équivalent sans ε-transition.

        Mêmes états et même état initial. Pour chaque état ``q`` et symbole
        ``a`` : ``δ'(q, a) = ε-fermeture(δ(ε-fermeture(q), a))``. Un état
        devient final si son ε-fermeture contient un état final. Pour un
        DFA, retourne une copie.

        Complexité
        ----------
        O(|Q|^2 * |Σ|) au pire.
        """
        self._require_simple()
        if isinstance(self, DFA):
            return self._build(
                self.states, self._moves_dict(), self._start(), self._finals()
            )
        moves = self._moves_dict()
        new_moves = {}
        finals = set()
        for q in self.states:
            closure = self.epsilon_closure([q])
            if closure & self._finals():
                finals.add(q)
            row = {}
            for symbol in self.input_symbols:
                reached = set()
                for p in closure:
                    reached |= moves[p].get(symbol, set())
                target = self.epsilon_closure(reached)
                if target:
                    row[symbol] = set(target)
            new_moves[q] = row
        return self._build(self.states, new_moves, self._start(), finals)

    # ------------------------------------------------------------------
    # Renommage des états
    # ------------------------------------------------------------------
    def relabeled(self, prefix: str = "q"):
        """Renomme les états ``q0, q1, ...`` dans l'ordre d'un parcours en
        largeur depuis l'état initial (états inaccessibles à la fin).

        Utile pour lire ou dessiner un automate dont les états sont des
        ensembles (après ``determinize``) ou des couples (après ``product``).
        Le langage est inchangé.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        self._require_simple()
        order = list(self.bfs_order())
        visited = set(order)
        order += sorted((q for q in self.states if q not in visited), key=repr)
        names = {q: f"{prefix}{i}" for i, q in enumerate(order)}
        moves = {
            names[q]: {a: {names[p] for p in targets} for a, targets in row.items()}
            for q, row in self._moves_dict().items()
        }
        return self._build(
            set(names.values()),
            moves,
            names[self._start()],
            {names[q] for q in self._finals()},
        )

    # ------------------------------------------------------------------
    # 38. Langage universel
    # ------------------------------------------------------------------
    def is_universal(self) -> bool:
        """Décide si le langage reconnu est Σ* (langage universel).

        On passe au complément (après déterminisation si nécessaire), puis on
        teste le langage vide : ``L = Σ*`` si et seulement si ``Σ* \\ L = ∅``.

        Complexité
        ----------
        O(2^|Q| * |Σ|) pour un NFA, O(|Q| * |Σ|) pour un DFA.
        """
        dfa = self if isinstance(self, DFA) else self.determinize()
        return dfa.complemented().is_empty()

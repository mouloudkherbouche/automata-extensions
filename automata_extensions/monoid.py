"""Monoïde syntaxique (monoïde de transition de l'automate minimal).

Pour un langage régulier ``L``, le monoïde syntaxique est le quotient de
``Σ*`` par la congruence ``u ~ v ⇔ ∀x,y : xuy ∈ L ⇔ xvy ∈ L``. Il est
isomorphe au monoïde de transition du DFA minimal complet de ``L`` : chaque
mot ``w`` agit sur les états par ``q ↦ δ*(q, w)`` et deux mots sont
équivalents s'ils agissent de la même façon.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, FrozenSet, List, Tuple

Transformation = Tuple[int, ...]


class SyntacticMonoid:
    """Monoïde fini donné par ses éléments (représentés par un mot minimal).

    Construit par ``DFA.syntactic_monoid()``. Les éléments sont désignés par
    leur plus court représentant (ordre longueur puis lexicographique) ; le
    mot vide ``""`` représente l'élément neutre.
    """

    def __init__(self, dfa):
        """``dfa`` : DFA minimal complet (``ExtendedDFA``)."""
        self._symbols = tuple(sorted(dfa.input_symbols))
        self._states = tuple(sorted(dfa.states, key=repr))
        index = {q: i for i, q in enumerate(self._states)}
        self._delta = {
            a: tuple(index[dfa.transitions[q][a]] for q in self._states) for a in self._symbols
        }
        self._initial = index[dfa.initial_state]
        self._finals = frozenset(index[q] for q in dfa.final_states)
        identity: Transformation = tuple(range(len(self._states)))
        self._elements: Dict[Transformation, str] = {identity: ""}
        queue = deque([identity])
        while queue:
            current = queue.popleft()
            for a in self._symbols:
                nxt = tuple(self._delta[a][i] for i in current)
                if nxt not in self._elements:
                    self._elements[nxt] = self._elements[current] + a
                    queue.append(nxt)
        self._by_word = {word: t for t, word in self._elements.items()}

    # ------------------------------------------------------------------
    def _transformation(self, word: str) -> Transformation:
        current: Transformation = tuple(range(len(self._states)))
        for a in word:
            if a not in self._delta:
                raise ValueError(f"Lettre inconnue : {a!r}")
            current = tuple(self._delta[a][i] for i in current)
        return current

    @property
    def elements(self) -> Tuple[str, ...]:
        """Représentants des éléments, par longueur puis ordre alphabétique."""
        return tuple(sorted(self._by_word, key=lambda w: (len(w), w)))

    @property
    def size(self) -> int:
        """Nombre d'éléments du monoïde."""
        return len(self._elements)

    @property
    def identity(self) -> str:
        """Représentant de l'élément neutre (le mot vide)."""
        return ""

    def element_of(self, word: str) -> str:
        """Représentant de la classe de ``word``.

        Complexité : O(|word| × |Q|).
        """
        return self._elements[self._transformation(word)]

    def multiply(self, u: str, v: str) -> str:
        """Représentant de la classe de ``uv``.

        Complexité : O((|u| + |v|) × |Q|).
        """
        return self.element_of(u + v)

    def multiplication_table(self) -> Dict[Tuple[str, str], str]:
        """Table complète ``(x, y) ↦ x·y`` sur les représentants.

        Complexité : O(size² × |Q|).
        """
        return {(x, y): self.multiply(x, y) for x in self.elements for y in self.elements}

    def is_commutative(self) -> bool:
        """Vrai si ``xy = yx`` pour tous les éléments.

        Complexité : O(size² × |Q|).
        """
        return all(self.multiply(x, y) == self.multiply(y, x) for x in self.elements for y in self.elements)

    def idempotents(self) -> FrozenSet[str]:
        """Éléments ``e`` tels que ``ee = e``.

        Complexité : O(size × |Q|).
        """
        return frozenset(e for e in self.elements if self.multiply(e, e) == e)

    def zero(self):
        """Élément absorbant ``0`` (``0x = x0 = 0``), ou ``None`` s'il n'y en a pas.

        Complexité : O(size² × |Q|).
        """
        for z in self.elements:
            if all(self.multiply(z, x) == z == self.multiply(x, z) for x in self.elements):
                return z
        return None

    def is_aperiodic(self) -> bool:
        """Vrai si chaque ``x`` vérifie ``x^k = x^(k+1)`` pour un ``k``.

        Par le théorème de Schützenberger, le langage est alors sans étoile
        (définissable avec union, complément et concaténation, sans étoile).

        Complexité : O(size² × |Q|) au pire.
        """
        for x in self.elements:
            power, seen = x, set()
            while True:
                following = self.multiply(power, x)
                if following == power:
                    break
                if power in seen:
                    return False
                seen.add(power)
                power = following
        return True

    def accepting_elements(self) -> FrozenSet[str]:
        """Image syntaxique de ``L`` : éléments dont les mots sont dans ``L``.

        Complexité : O(size).
        """
        return frozenset(
            word for t, word in self._elements.items() if t[self._initial] in self._finals
        )

    def to_text(self) -> str:
        """Table de multiplication en texte (ε pour le neutre).

        Complexité : O(size² × |Q|).
        """
        names = {w: (w or "ε") for w in self.elements}
        width = max(len(n) for n in names.values()) + 1
        rows = ["·".ljust(width) + "".join(names[y].ljust(width) for y in self.elements)]
        for x in self.elements:
            rows.append(
                names[x].ljust(width)
                + "".join(names[self.multiply(x, y)].ljust(width) for y in self.elements)
            )
        return "\n".join(rows)

    def __repr__(self) -> str:
        return f"SyntacticMonoid(size={self.size})"

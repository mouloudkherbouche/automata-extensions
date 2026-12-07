"""Morphismes de monoïdes libres : image et image réciproque d'un langage.

Un morphisme ``h : Σ* → Γ*`` est déterminé par l'image de chaque lettre ;
``h(uv) = h(u)h(v)`` et ``h(ε) = ε``. Les langages réguliers sont clos par
image directe et par image réciproque.
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Iterable, Mapping, Optional


class Morphism:
    """Morphisme immuable défini par ``{lettre: image}``.

    >>> h = Morphism({"a": "01", "b": ""})
    >>> h.apply("abab")
    '0101'
    """

    def __init__(self, images: Mapping[str, str]):
        if not images:
            raise ValueError("Un morphisme doit définir au moins une lettre.")
        for letter in images:
            if len(letter) != 1:
                raise ValueError(f"Une lettre est un seul caractère : {letter!r}")
        self._images: Dict[str, str] = dict(images)

    @property
    def images(self) -> Dict[str, str]:
        """Copie de la table ``lettre -> image``."""
        return dict(self._images)

    @property
    def source_alphabet(self) -> FrozenSet[str]:
        """Alphabet de départ (les lettres définies)."""
        return frozenset(self._images)

    @property
    def target_alphabet(self) -> FrozenSet[str]:
        """Lettres qui apparaissent dans les images."""
        return frozenset(c for image in self._images.values() for c in image)

    def apply(self, word: str) -> str:
        """Image d'un mot. Lève ``ValueError`` pour une lettre inconnue.

        Complexité : O(|image|).
        """
        try:
            return "".join(self._images[c] for c in word)
        except KeyError as error:
            raise ValueError(f"Lettre non définie par le morphisme : {error.args[0]!r}") from None

    __call__ = apply

    def compose(self, other: "Morphism") -> "Morphism":
        """Composé ``self ∘ other`` : ``w ↦ self(other(w))``.

        Complexité : O(|alphabet| × taille des images).
        """
        return Morphism({a: self.apply(image) for a, image in other._images.items()})

    def is_epsilon_free(self) -> bool:
        """Vrai si aucune lettre n'a pour image le mot vide.

        Complexité : O(|alphabet|).
        """
        return all(self._images.values())

    def __eq__(self, other) -> bool:
        return isinstance(other, Morphism) and self._images == other._images

    def __hash__(self) -> int:
        return hash(frozenset(self._images.items()))

    def __repr__(self) -> str:
        return f"Morphism({self._images!r})"

    # ------------------------------------------------------------------
    def image(self, automaton, target_alphabet: Optional[Iterable[str]] = None):
        """Automate (``ExtendedNFA``) pour ``h(L)`` ; ``automaton`` reconnaît ``L``.

        Chaque transition ``p -a-> q`` est remplacée par un chemin qui épelle
        ``h(a)`` (une ε-transition si ``h(a) = ε``). Les lettres de
        l'automate doivent être définies par le morphisme.

        Complexité : O(|δ| × taille maximale d'une image).
        """
        from .fa.mixins.langages import as_extended, make_nfa

        automaton = as_extended(automaton)
        automaton._require_simple()
        unknown = automaton.input_symbols - self.source_alphabet
        if unknown:
            raise ValueError(f"Lettres sans image : {sorted(unknown)}")
        sigma = frozenset(target_alphabet) if target_alphabet is not None else self.target_alphabet
        if not self.target_alphabet <= sigma:
            raise ValueError("L'alphabet d'arrivée doit contenir les lettres des images.")
        moves: Dict[object, Dict[str, set]] = {q: {} for q in automaton.states}
        for src, symbol, dst in automaton._edges():
            image = "" if symbol == "" else self._images[symbol]
            current = src
            if not image:
                moves[current].setdefault("", set()).add(dst)
                continue
            for index, letter in enumerate(image):
                if index == len(image) - 1:
                    nxt = dst
                else:
                    nxt = ("image", src, symbol, dst, index)
                    moves.setdefault(nxt, {})
                moves[current].setdefault(letter, set()).add(nxt)
                current = nxt
        return make_nfa(sigma, moves, automaton._start(), automaton._finals())

    def inverse_image(self, automaton):
        """DFA complet pour ``h⁻¹(L) = {w | h(w) ∈ L}``, sur l'alphabet source.

        L'automate est d'abord déterminisé (complet) ; puis ``δ'(q, a)``
        est l'état atteint en lisant ``h(a)`` depuis ``q``. Même ensemble
        d'états, mêmes états finaux. Les lettres des images doivent
        appartenir à l'alphabet de ``automaton``.

        Complexité : O(|Q| × |alphabet source| × taille maximale d'une image),
        plus le coût de la déterminisation si l'automate est un NFA.
        """
        from .fa.dfa import ExtendedDFA
        from .fa.mixins.langages import as_extended

        automaton = as_extended(automaton)
        outside = self.target_alphabet - automaton.input_symbols
        if outside:
            raise ValueError(f"Lettres hors de l'alphabet de l'automate : {sorted(outside)}")
        dfa = automaton.determinize()
        transitions = {}
        for state in dfa.states:
            row = {}
            for letter, image in self._images.items():
                current = state
                for c in image:
                    current = dfa.transitions[current][c]
                row[letter] = current
            transitions[state] = row
        return ExtendedDFA(
            states=dfa.states,
            input_symbols=self.source_alphabet,
            transitions=transitions,
            initial_state=dfa.initial_state,
            final_states=dfa.final_states,
        )

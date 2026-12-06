"""Mixin de simulation : ε-fermeture, trace d'exécution, reconnaissance.

Valable pour les DFA et les NFA (avec ε-transitions). Non supporté pour un
GNFA, dont les transitions sont des expressions régulières.

Références : Hopcroft, Motwani & Ullman, chapitres 2 et 3.
"""

from __future__ import annotations

from typing import Any, FrozenSet, Hashable, Iterable, Sequence, Tuple

State = Hashable


class SimulationMixin:
    """Exécution d'un automate sur un mot."""

    # ------------------------------------------------------------------
    # 34. ε-fermeture
    # ------------------------------------------------------------------
    def epsilon_closure(self, states: Iterable[State]) -> FrozenSet[State]:
        """Calcule l'ε-fermeture d'un ensemble d'états.

        C'est l'ensemble des états atteignables depuis ``states`` en ne
        suivant que des ε-transitions (le chemin vide compte : chaque état
        de départ appartient à sa fermeture). Pour un DFA, la fermeture d'un
        ensemble est l'ensemble lui-même.

        Paramètres
        ----------
        states : itérable d'états de l'automate.

        Lève
        ----
        ValueError
            Si un état est inconnu.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        self._require_simple()
        start = list(states)
        for q in start:
            self._check_state(q)
        moves = self._moves_dict()
        closure = set(start)
        stack = list(start)
        while stack:
            q = stack.pop()
            for p in moves[q].get("", ()):
                if p not in closure:
                    closure.add(p)
                    stack.append(p)
        return frozenset(closure)

    def _read_from(self, states: Iterable[State], word: Sequence[Any]) -> FrozenSet[State]:
        """États atteints en lisant ``word`` depuis un ensemble d'états.

        Applique l'ε-fermeture avant la lecture et après chaque symbole. Le
        résultat est vide en cas de blocage. Lève ``ValueError`` si un
        symbole n'est pas dans l'alphabet.
        """
        self._require_simple()
        symbols = tuple(word)
        for symbol in symbols:
            if symbol not in self.input_symbols:
                raise ValueError(f"Symbole hors de l'alphabet : {symbol!r}")
        moves = self._moves_dict()
        current = self.epsilon_closure(states)
        for symbol in symbols:
            reached = set()
            for q in current:
                reached |= moves[q].get(symbol, set())
            current = self.epsilon_closure(reached)
            if not current:
                break
        return current

    def epsilon_closure_of(self, state: State) -> FrozenSet[State]:
        """ε-fermeture d'un seul état (voir :meth:`epsilon_closure`).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        return self.epsilon_closure([state])

    # ------------------------------------------------------------------
    # 16. Trace d'exécution
    # ------------------------------------------------------------------
    def trace(self, word: Sequence[Any]) -> Tuple[FrozenSet[State], ...]:
        """Calcule la trace d'exécution d'un mot.

        La trace contient l'ensemble des états actifs (après ε-fermeture)
        avant la lecture et après chaque symbole. Pour un DFA, chaque
        ensemble est un singleton. Si plus aucun état n'est actif (blocage),
        la lecture s'arrête et le dernier ensemble de la trace est vide.

        Paramètres
        ----------
        word : chaîne (un symbole par caractère) ou séquence de symboles.

        Retourne
        --------
        tuple de frozenset
            Éléments d'indice 0 à ``len(word)`` au plus.

        Lève
        ----
        ValueError
            Si un symbole n'appartient pas à l'alphabet.

        Complexité
        ----------
        O(|word| * (|Q| + |E|))
        """
        self._require_simple()
        symbols = tuple(word)
        for symbol in symbols:
            if symbol not in self.input_symbols:
                raise ValueError(f"Symbole hors de l'alphabet : {symbol!r}")
        moves = self._moves_dict()
        current = self.epsilon_closure([self._start()])
        steps = [current]
        for symbol in symbols:
            reached = set()
            for q in current:
                reached |= moves[q].get(symbol, set())
            current = self.epsilon_closure(reached)
            steps.append(current)
            if not current:
                break
        return tuple(steps)

    # ------------------------------------------------------------------
    # 15. Reconnaissance d'un mot
    # ------------------------------------------------------------------
    def accepts_word(self, word: Sequence[Any]) -> bool:
        """Décide si l'automate reconnaît ``word`` (simulation).

        Le mot est accepté si, après lecture complète, l'un des états actifs
        est final. Équivalent de ``accepts_input`` de automata-lib, mais
        écrit à partir de :meth:`trace` (donc lisible et pédagogique).

        Complexité
        ----------
        O(|word| * (|Q| + |E|))
        """
        last = self.trace(word)[-1]
        return bool(last & self._finals())

    def run(self, word: Sequence[Any]) -> str:
        """Décrit l'exécution d'un mot sous forme de texte.

        Exemple : ``q0 → q1 → q2 → accept``. Pour un automate
        non déterministe, les ensembles d'états actifs sont affichés entre
        accolades. ``∅`` indique un blocage.

        Complexité
        ----------
        O(|word| * (|Q| + |E|))
        """
        steps = self.trace(word)

        def show(active: FrozenSet[State]) -> str:
            if not active:
                return "∅"
            names = sorted(str(q) for q in active)
            return names[0] if len(names) == 1 else "{" + ", ".join(names) + "}"

        verdict = "accept" if steps[-1] & self._finals() else "reject"
        return " → ".join([show(s) for s in steps] + [verdict])

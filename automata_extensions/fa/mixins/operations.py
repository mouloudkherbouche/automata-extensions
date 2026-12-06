"""Mixin d'opérations : complétion, complément, produit, miroir, déterminisme.

Chaque méthode retourne un *nouvel* automate et ne modifie jamais ``self``.
Les noms évitent volontairement ceux de automata-lib (``complement``,
``union``, ``reverse``...) afin de ne rien masquer : on utilise ``complete``,
``complemented``, ``product`` et ``mirror``.

Références : Hopcroft, Motwani & Ullman, chapitres 2, 4 et 5.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Dict, Hashable, List, Optional, Tuple

from automata.fa.dfa import DFA

State = Hashable

# Condition d'acceptation d'une paire (état de A, état de B) selon l'opération
ACCEPT_RULES: Dict[str, Callable[[bool, bool], bool]] = {
    "and": lambda in_a, in_b: in_a and in_b,  # intersection
    "or": lambda in_a, in_b: in_a or in_b,  # union
    "diff": lambda in_a, in_b: in_a and not in_b,  # différence A \ B
    "xor": lambda in_a, in_b: in_a != in_b,  # différence symétrique
}


def fresh_state(base: str, existing) -> str:
    """Retourne un nom d'état absent de ``existing`` (``base``, ``base_``...)."""
    name = base
    while name in existing:
        name += "_"
    return name


def format_word(symbols: List[Any]):
    """Chaîne si tous les symboles sont des chaînes, sinon tuple."""
    if all(isinstance(s, str) for s in symbols):
        return "".join(symbols)
    return tuple(symbols)


def deterministic_pair(left, right):
    """Prépare deux DFA complets sur le même alphabet pour un produit.

    ``right`` peut être un DFA quelconque de automata-lib. Retourne deux
    ``ExtendedDFA`` complets (nouveaux objets).
    """
    from ..dfa import ExtendedDFA  # import tardif : évite un import circulaire

    if not isinstance(left, DFA) or not isinstance(right, DFA):
        raise NotImplementedError(
            "Cette opération est disponible pour les DFA. Pour un NFA, "
            "déterminisez d'abord l'automate."
        )
    if left.input_symbols != right.input_symbols:
        raise ValueError(
            "Les deux automates doivent avoir le même alphabet "
            f"({sorted(left.input_symbols)} != {sorted(right.input_symbols)})."
        )
    a = left.complete()
    other = right if isinstance(right, ExtendedDFA) else ExtendedDFA.from_dfa(right)
    return a, other.complete()


def explore_product(a, b):
    """Construction paresseuse (BFS) des paires d'états accessibles.

    ``a`` et ``b`` sont deux DFA complets sur le même alphabet.

    Retourne ``(départ, ordre, transitions, parent)`` où ``parent[paire]``
    vaut ``(paire précédente, symbole)`` : cela permet de reconstruire un
    plus court mot menant à une paire.
    """
    symbols = sorted(a.input_symbols, key=repr)
    start = (a.initial_state, b.initial_state)
    order = [start]
    parent: Dict[Tuple, Optional[Tuple]] = {start: None}
    transitions: Dict[Tuple, Dict[Any, Tuple]] = {}
    queue = deque([start])
    while queue:
        pair = queue.popleft()
        p, q = pair
        row = {}
        for symbol in symbols:
            nxt = (a.transitions[p][symbol], b.transitions[q][symbol])
            row[symbol] = nxt
            if nxt not in parent:
                parent[nxt] = (pair, symbol)
                order.append(nxt)
                queue.append(nxt)
        transitions[pair] = row
    return start, order, transitions, parent


class OperationsMixin:
    """Prédicats structurels et opérations qui construisent un automate."""

    # ------------------------------------------------------------------
    # 33. Déterminisme
    # ------------------------------------------------------------------
    def is_deterministic(self) -> bool:
        """Teste si l'automate est déterministe.

        Vrai si aucun état n'a deux transitions de même symbole et si
        aucune transition ε n'existe. Un automate partiel peut être
        déterministe (il n'est alors pas complet).

        Complexité
        ----------
        O(|E|)
        """
        self._require_simple()
        for row in self._moves_dict().values():
            for symbol, targets in row.items():
                if symbol == "" or len(targets) > 1:
                    return False
        return True

    # ------------------------------------------------------------------
    # 20-21. Complétude et complétion
    # ------------------------------------------------------------------
    def is_complete(self) -> bool:
        """Teste si chaque état possède une transition pour chaque symbole.

        Complexité
        ----------
        O(|Q| * |Σ|)
        """
        self._require_simple()
        moves = self._moves_dict()
        return all(
            bool(moves[q].get(a)) for q in self.states for a in self.input_symbols
        )

    def complete(self, sink_name: str = "sink"):
        """Complète l'automate avec un état puits.

        Toute transition manquante est redirigée vers un nouvel état non
        final qui boucle sur tous les symboles. Si l'automate est déjà
        complet, aucun état n'est ajouté. Le langage est inchangé.

        Paramètres
        ----------
        sink_name : nom souhaité pour le puits (modifié s'il est déjà pris).

        Retourne
        --------
        Un nouvel automate du même type.

        Complexité
        ----------
        O(|Q| * |Σ|)
        """
        self._require_simple()
        moves = self._moves_dict()
        missing = [
            (q, a) for q in self.states for a in self.input_symbols if not moves[q].get(a)
        ]
        states = set(self.states)
        if missing:
            sink = fresh_state(sink_name, states)
            states.add(sink)
            for q, a in missing:
                moves[q][a] = {sink}
            moves[sink] = {a: {sink} for a in self.input_symbols}
        return self._build(states, moves, self._start(), self._finals())

    # ------------------------------------------------------------------
    # 22. Complément
    # ------------------------------------------------------------------
    def complemented(self):
        """Construit l'automate du langage complémentaire ``Σ* \\ L``.

        On complète d'abord l'automate (oublier cette étape est l'erreur
        classique), puis on échange états finaux et non finaux. Disponible
        pour les DFA ; un NFA doit être déterminisé au préalable.

        Complexité
        ----------
        O(|Q| * |Σ|)
        """
        if not isinstance(self, DFA):
            raise NotImplementedError(
                "Le complément est disponible pour les DFA. Pour un NFA, "
                "déterminisez d'abord l'automate."
            )
        full = self.complete()
        return full._build(
            full.states,
            full._moves_dict(),
            full.initial_state,
            full.states - full.final_states,
        )

    # ------------------------------------------------------------------
    # 23. Produit cartésien (construction paresseuse)
    # ------------------------------------------------------------------
    def product(self, other, accept: str = "and"):
        """Construit l'automate produit avec ``other`` (DFA).

        Seules les paires d'états accessibles sont construites (parcours en
        largeur depuis le couple des états initiaux). Les deux automates
        sont d'abord complétés ; ils doivent avoir le même alphabet.

        Paramètres
        ----------
        other : DFA de automata-lib (ou ``ExtendedDFA``).
        accept : règle d'acceptation d'une paire ``(p, q)`` :
            ``"and"`` (intersection), ``"or"`` (union), ``"diff"``
            (``L(self) \\ L(other)``) ou ``"xor"`` (différence symétrique).

        Retourne
        --------
        ExtendedDFA
            Ses états sont des couples ``(état de self, état de other)``.

        Lève
        ----
        ValueError
            Si les alphabets diffèrent ou si ``accept`` est inconnu.

        Complexité
        ----------
        O(|Q1| * |Q2| * |Σ|) au pire, souvent beaucoup moins.
        """
        if accept not in ACCEPT_RULES:
            raise ValueError(
                f"Règle inconnue {accept!r} ; choix : {sorted(ACCEPT_RULES)}"
            )
        a, b = deterministic_pair(self, other)
        start, order, transitions, _ = explore_product(a, b)
        rule = ACCEPT_RULES[accept]
        finals = {
            pair
            for pair in order
            if rule(pair[0] in a.final_states, pair[1] in b.final_states)
        }
        moves = {
            pair: {symbol: {nxt} for symbol, nxt in row.items()}
            for pair, row in transitions.items()
        }
        return a._build(set(order), moves, start, finals)

    # ------------------------------------------------------------------
    # 36. Miroir (reverse)
    # ------------------------------------------------------------------
    def mirror(self):
        """Construit un automate reconnaissant le langage miroir.

        On inverse toutes les transitions. Les anciens états finaux
        deviennent initiaux : comme un NFA n'a qu'un état initial, on
        ajoute un état initial avec des ε-transitions vers eux. L'ancien
        état initial devient l'unique état final.

        Retourne
        --------
        ExtendedNFA
            Un NFA (avec ε-transitions), même si ``self`` est un DFA.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        from ..nfa import ExtendedNFA  # import tardif : évite un import circulaire

        self._require_simple()
        moves = {q: {} for q in self.states}
        for src, symbol, dst in self._edges():
            moves[dst].setdefault(symbol, set()).add(src)
        new_start = fresh_state("init", self.states)
        old_finals = self._finals()
        moves[new_start] = {"": set(old_finals)} if old_finals else {}
        return ExtendedNFA(
            states=frozenset(moves),
            input_symbols=self.input_symbols,
            transitions={
                q: {a: frozenset(t) for a, t in row.items() if t}
                for q, row in moves.items()
            },
            initial_state=new_start,
            final_states=frozenset({self._start()}),
        )

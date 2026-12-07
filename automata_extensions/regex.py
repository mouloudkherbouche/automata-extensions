"""Expressions régulières immuables : syntaxe, dérivées, Thompson, Brzozowski.

Une expression est un arbre immuable (``Empty``, ``Epsilon``, ``Symbol``,
``Union``, ``Concat``, ``Star``). Les fonctions ``union``, ``concat`` et
``star`` sont des *constructeurs intelligents* : ils appliquent des
simplifications qui ne changent pas le langage (``∅|r = r``, ``εr = r``,
``r|r = r``, ``(r*)* = r*``...) et rangent les unions dans un ordre
canonique (associativité, commutativité, idempotence). Cette normalisation
garantit qu'un mot n'a qu'un nombre fini de dérivées distinctes, donc que
l'automate de Brzozowski est fini (théorème de Brzozowski).

Syntaxe acceptée par ``parse`` :

======================  ==================================================
``a``, ``b``, ``0``...  une lettre ou un chiffre (un symbole de l'alphabet)
``ε`` ou ``&``          le mot vide
``∅`` ou ``#``          le langage vide
``r|s`` ou ``r+s``      union
``rs``                  concaténation (juxtaposition)
``r*``                  étoile de Kleene
``( )``                 parenthèses
======================  ==================================================

Priorités : étoile > concaténation > union.

Références : Brzozowski (1964), Thompson (1968), Sipser ch. 1.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Optional, Tuple

EPSILON_SYMBOLS = ("ε", "&")
EMPTY_SYMBOLS = ("∅", "#")
UNION_SYMBOLS = ("|", "+")
SPECIAL = set("()*|+ε&∅#")


class Regex:
    """Classe de base des expressions régulières (immuables, hachables)."""

    # --- construction ---------------------------------------------------
    @staticmethod
    def parse(text: str) -> "Regex":
        """Analyse ``text`` et retourne l'expression correspondante.

        >>> Regex.parse("(a|b)*ab")
        Regex('(a|b)*ab')

        Lève ``ValueError`` si la syntaxe est incorrecte.

        Complexité : O(n) pour une chaîne de n caractères.
        """
        return parse(text)

    # --- propriétés -----------------------------------------------------
    def nullable(self) -> bool:
        """Indique si le mot vide appartient au langage (``ε ∈ L(r)``).

        Complexité : O(taille de l'expression).
        """
        raise NotImplementedError

    def alphabet(self) -> FrozenSet[str]:
        """Ensemble des symboles qui apparaissent dans l'expression.

        Complexité : O(taille de l'expression).
        """
        raise NotImplementedError

    def size(self) -> int:
        """Nombre de nœuds de l'arbre syntaxique.

        Complexité : O(taille de l'expression).
        """
        raise NotImplementedError

    # --- dérivées de Brzozowski ----------------------------------------
    def derivative(self, symbol: str) -> "Regex":
        """Dérivée de Brzozowski : ``a⁻¹L = {w | aw ∈ L}``.

        Règles : ``∂a(∅)=∂a(ε)=∅``, ``∂a(a)=ε``, ``∂a(b)=∅``,
        ``∂a(r|s)=∂a(r)|∂a(s)``, ``∂a(rs)=∂a(r)s | ν(r)∂a(s)``,
        ``∂a(r*)=∂a(r)r*`` (``ν(r)=ε`` si r est nullable, ``∅`` sinon).

        Complexité : O(taille de l'expression) avant normalisation.
        """
        raise NotImplementedError

    def derivative_word(self, word: str) -> "Regex":
        """Dérivée par un mot : ``∂ε(r)=r`` et ``∂aw(r)=∂w(∂a(r))``.

        Complexité : O(|word| × taille de l'expression).
        """
        result = self
        for symbol in word:
            result = result.derivative(symbol)
        return result

    def matches(self, word: str) -> bool:
        """Teste si ``word ∈ L(r)`` par dérivations successives.

        ``w ∈ L(r)`` si et seulement si ``∂w(r)`` est nullable.

        Complexité : O(|word| × taille de l'expression).
        """
        return self.derivative_word(word).nullable()

    # --- automates ------------------------------------------------------
    def to_nfa(self, alphabet: Optional[Iterable[str]] = None):
        """Construction de Thompson : ``ExtendedNFA`` avec ε-transitions.

        Chaque opérateur ajoute un nombre constant d'états : l'automate a au
        plus ``2 × taille`` états et un seul état final. ``alphabet`` doit
        contenir les symboles de l'expression (par défaut : exactement ceux-ci).

        Complexité : O(taille de l'expression).
        """
        return thompson(self, alphabet)

    def brzozowski_automaton(self, alphabet: Optional[Iterable[str]] = None):
        """Automate de Brzozowski : ``ExtendedDFA`` complet dont les états
        sont les dérivées de l'expression.

        L'état initial est ``r`` elle-même ; ``δ(s, a) = ∂a(s)`` ; un état est
        final s'il est nullable. Les états sont nommés par l'écriture de la
        dérivée (l'état puits s'appelle ``∅``).

        Complexité : O(k × |Σ| × taille) où k est le nombre de dérivées
        distinctes (fini grâce à la normalisation).
        """
        return brzozowski_automaton(self, alphabet)

    # --- affichage ------------------------------------------------------
    def __str__(self) -> str:
        return self._format(0)

    def __repr__(self) -> str:
        return f"Regex({str(self)!r})"

    def _format(self, parent: int) -> str:
        raise NotImplementedError

    def __or__(self, other: "Regex") -> "Regex":
        return union(self, other)

    def __add__(self, other: "Regex") -> "Regex":
        return union(self, other)

    def __mul__(self, other: "Regex") -> "Regex":
        return concat(self, other)


# Priorités d'affichage : union 0, concaténation 1, étoile 2, atome 3.
@dataclass(frozen=True, repr=False)
class Empty(Regex):
    """Le langage vide ``∅``."""

    def nullable(self):
        return False

    def alphabet(self):
        return frozenset()

    def size(self):
        return 1

    def derivative(self, symbol):
        return self

    def _format(self, parent):
        return "∅"


@dataclass(frozen=True, repr=False)
class Epsilon(Regex):
    """Le langage ``{ε}`` réduit au mot vide."""

    def nullable(self):
        return True

    def alphabet(self):
        return frozenset()

    def size(self):
        return 1

    def derivative(self, symbol):
        return EMPTY

    def _format(self, parent):
        return "ε"


@dataclass(frozen=True, repr=False)
class Symbol(Regex):
    """Un symbole ``a`` de l'alphabet."""

    char: str

    def nullable(self):
        return False

    def alphabet(self):
        return frozenset({self.char})

    def size(self):
        return 1

    def derivative(self, symbol):
        return EPSILON if symbol == self.char else EMPTY

    def _format(self, parent):
        return self.char


@dataclass(frozen=True, repr=False)
class Union(Regex):
    """Union ``left | right``."""

    left: Regex
    right: Regex

    def nullable(self):
        return self.left.nullable() or self.right.nullable()

    def alphabet(self):
        return self.left.alphabet() | self.right.alphabet()

    def size(self):
        return 1 + self.left.size() + self.right.size()

    def derivative(self, symbol):
        return union(self.left.derivative(symbol), self.right.derivative(symbol))

    def _format(self, parent):
        text = f"{self.left._format(0)}|{self.right._format(0)}"
        return f"({text})" if parent > 0 else text


@dataclass(frozen=True, repr=False)
class Concat(Regex):
    """Concaténation ``left right``."""

    left: Regex
    right: Regex

    def nullable(self):
        return self.left.nullable() and self.right.nullable()

    def alphabet(self):
        return self.left.alphabet() | self.right.alphabet()

    def size(self):
        return 1 + self.left.size() + self.right.size()

    def derivative(self, symbol):
        first = concat(self.left.derivative(symbol), self.right)
        if self.left.nullable():
            return union(first, self.right.derivative(symbol))
        return first

    def _format(self, parent):
        text = f"{self.left._format(1)}{self.right._format(1)}"
        return f"({text})" if parent > 1 else text


@dataclass(frozen=True, repr=False)
class Star(Regex):
    """Étoile de Kleene ``inner*``."""

    inner: Regex

    def nullable(self):
        return True

    def alphabet(self):
        return self.inner.alphabet()

    def size(self):
        return 1 + self.inner.size()

    def derivative(self, symbol):
        return concat(self.inner.derivative(symbol), self)

    def _format(self, parent):
        return f"{self.inner._format(3)}*"


EMPTY = Empty()
EPSILON = Epsilon()


# ----------------------------------------------------------------------
# Constructeurs intelligents (simplifications + forme canonique)
# ----------------------------------------------------------------------
def _union_terms(expr: Regex) -> List[Regex]:
    """Aplatit une union imbriquée en liste de termes."""
    if isinstance(expr, Union):
        return _union_terms(expr.left) + _union_terms(expr.right)
    return [expr]


def _concat_factors(expr: Regex) -> List[Regex]:
    """Aplatit une concaténation imbriquée en liste de facteurs."""
    if isinstance(expr, Concat):
        return _concat_factors(expr.left) + _concat_factors(expr.right)
    return [expr]


def union(left: Regex, right: Regex) -> Regex:
    """Union normalisée : ``∅`` neutre, doublons supprimés, termes triés.

    Complexité : O(k log k) pour k termes.
    """
    terms = {t for t in _union_terms(left) + _union_terms(right) if t != EMPTY}
    if not terms:
        return EMPTY
    ordered = sorted(terms, key=lambda t: (t.size(), str(t)))
    result = ordered[-1]
    for term in reversed(ordered[:-1]):
        result = Union(term, result)
    return result


def concat(left: Regex, right: Regex) -> Regex:
    """Concaténation normalisée : ``ε`` neutre, ``∅`` absorbant, associée à
    droite.

    Complexité : O(k) pour k facteurs.
    """
    factors = _concat_factors(left) + _concat_factors(right)
    if EMPTY in factors:
        return EMPTY
    factors = [f for f in factors if f != EPSILON]
    if not factors:
        return EPSILON
    result = factors[-1]
    for factor in reversed(factors[:-1]):
        result = Concat(factor, result)
    return result


def star(inner: Regex) -> Regex:
    """Étoile normalisée : ``∅* = ε* = ε`` et ``(r*)* = r*``.

    Complexité : O(1).
    """
    if inner in (EMPTY, EPSILON):
        return EPSILON
    if isinstance(inner, Star):
        return inner
    return Star(inner)


def arden_lemma(a: Regex, b: Regex) -> Regex:
    """Lemme d'Arden : la plus petite solution de ``X = a·X | b`` est ``a*·b``.

    Elle est unique si ``a`` n'est pas nullable (``ε ∉ L(a)``).

    Complexité : O(1) (construction de l'expression).
    """
    return concat(star(a), b)


def symbol(char: str) -> Regex:
    """Expression réduite à un symbole."""
    if len(char) != 1:
        raise ValueError(f"Un symbole est un seul caractère, reçu {char!r}.")
    return Symbol(char)


def union_all(terms: Iterable[Regex]) -> Regex:
    """Union d'une famille d'expressions (``∅`` si elle est vide)."""
    result: Regex = EMPTY
    for term in terms:
        result = union(result, term)
    return result


def word_regex(word: str) -> Regex:
    """Expression qui reconnaît exactement ``word`` (``ε`` si vide)."""
    result: Regex = EPSILON
    for char in word:
        result = concat(result, Symbol(char))
    return result


# ----------------------------------------------------------------------
# Analyse syntaxique (descente récursive)
# ----------------------------------------------------------------------
def parse(text: str) -> Regex:
    """Analyse une expression régulière (voir la table du module)."""
    tokens = [c for c in text if not c.isspace()]
    if not tokens:
        raise ValueError("Expression vide : écrire ε pour le mot vide.")
    position = 0

    def peek() -> Optional[str]:
        return tokens[position] if position < len(tokens) else None

    def parse_union() -> Regex:
        nonlocal position
        result = parse_concat()
        while peek() in UNION_SYMBOLS:
            position += 1
            result = union(result, parse_concat())
        return result

    def parse_concat() -> Regex:
        result = parse_star()
        while peek() is not None and peek() not in UNION_SYMBOLS + (")",):
            result = concat(result, parse_star())
        return result

    def parse_star() -> Regex:
        nonlocal position
        result = parse_atom()
        while peek() == "*":
            position += 1
            result = star(result)
        return result

    def parse_atom() -> Regex:
        nonlocal position
        char = peek()
        if char is None:
            raise ValueError("Expression incomplète : opérande attendu.")
        position += 1
        if char == "(":
            inner = parse_union()
            if peek() != ")":
                raise ValueError("Parenthèse fermante manquante.")
            position += 1
            return inner
        if char in EPSILON_SYMBOLS:
            return EPSILON
        if char in EMPTY_SYMBOLS:
            return EMPTY
        if char in SPECIAL:
            raise ValueError(f"Caractère inattendu {char!r} (position {position}).")
        return Symbol(char)

    result = parse_union()
    if position != len(tokens):
        raise ValueError(f"Caractère inattendu {peek()!r} (position {position + 1}).")
    return result


# ----------------------------------------------------------------------
# Construction de Thompson
# ----------------------------------------------------------------------
def thompson(expr: Regex, alphabet: Optional[Iterable[str]] = None):
    """Construction de Thompson (voir ``Regex.to_nfa``)."""
    from .fa.mixins.langages import make_nfa

    sigma = frozenset(alphabet) if alphabet is not None else expr.alphabet()
    missing = expr.alphabet() - sigma
    if missing:
        raise ValueError(f"Symboles absents de l'alphabet : {sorted(missing)}")
    moves: Dict[str, Dict[str, set]] = {}
    counter = [0]

    def new_state() -> str:
        name = f"t{counter[0]}"
        counter[0] += 1
        moves[name] = {}
        return name

    def link(src: str, label: str, dst: str) -> None:
        moves[src].setdefault(label, set()).add(dst)

    def build(node: Regex) -> Tuple[str, str]:
        """Retourne (entrée, sortie) du fragment associé à ``node``."""
        entry, exit_ = new_state(), new_state()
        if isinstance(node, Epsilon):
            link(entry, "", exit_)
        elif isinstance(node, Symbol):
            link(entry, node.char, exit_)
        elif isinstance(node, Union):
            for part in (node.left, node.right):
                p_in, p_out = build(part)
                link(entry, "", p_in)
                link(p_out, "", exit_)
        elif isinstance(node, Concat):
            l_in, l_out = build(node.left)
            r_in, r_out = build(node.right)
            link(entry, "", l_in)
            link(l_out, "", r_in)
            link(r_out, "", exit_)
        elif isinstance(node, Star):
            i_in, i_out = build(node.inner)
            link(entry, "", i_in)
            link(entry, "", exit_)
            link(i_out, "", i_in)
            link(i_out, "", exit_)
        # Empty : aucun lien, la sortie est inaccessible
        return entry, exit_

    start, end = build(expr)
    return make_nfa(sigma, moves, start, {end})


# ----------------------------------------------------------------------
# Automate de Brzozowski
# ----------------------------------------------------------------------
def brzozowski_automaton(expr: Regex, alphabet: Optional[Iterable[str]] = None):
    """Automate des dérivées (voir ``Regex.brzozowski_automaton``)."""
    from .fa.dfa import ExtendedDFA

    sigma = frozenset(alphabet) if alphabet is not None else expr.alphabet()
    missing = expr.alphabet() - sigma
    if missing:
        raise ValueError(f"Symboles absents de l'alphabet : {sorted(missing)}")
    symbols = sorted(sigma)
    seen: Dict[Regex, Dict[str, Regex]] = {}
    queue = deque([expr])
    seen[expr] = {}
    while queue:
        current = queue.popleft()
        for a in symbols:
            target = current.derivative(a)
            seen[current][a] = target
            if target not in seen:
                seen[target] = {}
                queue.append(target)
    name = {r: str(r) for r in seen}
    return ExtendedDFA(
        states=frozenset(name.values()),
        input_symbols=sigma,
        transitions={name[r]: {a: name[t] for a, t in row.items()} for r, row in seen.items()},
        initial_state=name[expr],
        final_states=frozenset(name[r] for r in seen if r.nullable()),
    )

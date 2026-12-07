"""Grammaires régulières (linéaires à droite) et arbres de dérivation.

Une grammaire linéaire à droite n'a que des règles de la forme
``A → w B``, ``A → w`` ou ``A → ε`` (``w`` : suite de terminaux, ``B`` :
variable). Elle engendre exactement les langages réguliers.

Une règle est représentée par un couple ``(w, B)`` où ``B`` vaut ``None`` si
la règle ne contient pas de variable : ``aS`` → ``("a", "S")``, ``b`` →
``("b", None)``, ``ε`` → ``("", None)``.

Références : Hopcroft, Motwani & Ullman ch. 3 ; Sipser ch. 1.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Tuple

Production = Tuple[str, Optional[str]]  # (suite de terminaux, variable ou None)
EPSILON_NAMES = ("ε", "&", "")


def format_production(production: Production) -> str:
    """Écriture d'une règle : ``("a", "S")`` → ``"aS"``, ``("", None)`` → ``"ε"``."""
    word, variable = production
    text = word + (variable or "")
    return text if text else "ε"


@dataclass(frozen=True)
class Tree:
    """Arbre de dérivation (immuable) : ``label`` et ``children``.

    Les feuilles sont des terminaux ou ``ε``.
    """

    label: str
    children: Tuple["Tree", ...] = ()

    def yield_word(self) -> str:
        """Mot lu sur les feuilles, de gauche à droite (``ε`` ignoré).

        Complexité : O(nombre de nœuds).
        """
        if not self.children:
            return "" if self.label == "ε" else self.label
        return "".join(child.yield_word() for child in self.children)

    def depth(self) -> int:
        """Hauteur de l'arbre (une feuille seule a la hauteur 0).

        Complexité : O(nombre de nœuds).
        """
        return 0 if not self.children else 1 + max(c.depth() for c in self.children)

    def to_text(self) -> str:
        """Dessin de l'arbre en texte (caractères ``├──`` et ``└──``).

        Complexité : O(nombre de nœuds).
        """
        lines = [self.label]

        def walk(node: "Tree", prefix: str) -> None:
            for index, child in enumerate(node.children):
                last = index == len(node.children) - 1
                lines.append(f"{prefix}{'└── ' if last else '├── '}{child.label}")
                walk(child, prefix + ("    " if last else "│   "))

        walk(self, "")
        return "\n".join(lines)

    def to_dot(self) -> str:
        """Description Graphviz (DOT) de l'arbre.

        Complexité : O(nombre de nœuds).
        """
        lines = ["digraph arbre {", "  node [shape=plaintext];"]
        counter = [0]

        def walk(node: "Tree") -> int:
            ident = counter[0]
            counter[0] += 1
            label = node.label.replace('"', '\\"')
            lines.append(f'  n{ident} [label="{label}"];')
            for child in node.children:
                lines.append(f"  n{ident} -> n{walk(child)};")
            return ident

        walk(self)
        lines.append("}")
        return "\n".join(lines)


class RegularGrammar:
    """Grammaire linéaire à droite immuable.

    Paramètres
    ----------
    productions : ``{variable: [corps, ...]}`` où un corps est une chaîne
        (``"aS"``, ``"b"``, ``"ε"``) ou un couple ``(mot, variable|None)``.
    start : variable de départ.
    terminals : alphabet (par défaut : terminaux apparaissant dans les règles).

    Lève ``ValueError`` si une règle n'est pas linéaire à droite.
    """

    def __init__(self, productions: Mapping[str, Iterable], start: str, terminals: Optional[Iterable[str]] = None):
        variables = frozenset(productions)
        if start not in variables:
            raise ValueError(f"Variable de départ inconnue : {start!r}")
        rules: Dict[str, FrozenSet[Production]] = {}
        for head, bodies in productions.items():
            parsed = {self._parse_body(body, variables) for body in bodies}
            rules[head] = frozenset(parsed)
        used = {c for bodies in rules.values() for word, _ in bodies for c in word}
        alphabet = frozenset(terminals) if terminals is not None else frozenset(used)
        if not used <= alphabet:
            raise ValueError(f"Terminaux hors alphabet : {sorted(used - alphabet)}")
        if alphabet & variables:
            raise ValueError("Un symbole ne peut pas être à la fois variable et terminal.")
        self._variables = variables
        self._terminals = alphabet
        self._productions = rules
        self._start = start

    # ------------------------------------------------------------------
    @staticmethod
    def _parse_body(body, variables: FrozenSet[str]) -> Production:
        if isinstance(body, tuple):
            word, variable = body
            if variable is not None and variable not in variables:
                raise ValueError(f"Variable inconnue : {variable!r}")
            return (word, variable)
        if body in EPSILON_NAMES:
            return ("", None)
        for variable in sorted(variables, key=len, reverse=True):
            if body.endswith(variable):
                word = body[: -len(variable)]
                break
        else:
            variable, word = None, body
        if any(c in variables for c in word):
            raise ValueError(f"Règle non linéaire à droite : {body!r}")
        return (word, variable)

    @classmethod
    def from_text(cls, text: str) -> "RegularGrammar":
        """Construit une grammaire depuis un texte, une ligne par variable ::

            S -> aS | bA | ε
            A -> b

        La première ligne donne la variable de départ. Les variables sont les
        membres gauches ; tout autre caractère est un terminal (``ε`` et ``&``
        désignent le mot vide). ``->`` ou ``→`` séparent les deux membres.

        Complexité : O(taille du texte).
        """
        productions: Dict[str, List[str]] = {}
        start = None
        for line in text.strip().splitlines():
            if not line.strip():
                continue
            head, _, rest = line.replace("→", "->").partition("->")
            head = head.strip()
            if not head or not rest:
                raise ValueError(f"Ligne incorrecte : {line!r}")
            start = start or head
            productions.setdefault(head, []).extend(b.strip() for b in rest.split("|"))
        if start is None:
            raise ValueError("Grammaire vide.")
        return cls(productions, start)

    # ------------------------------------------------------------------
    @property
    def variables(self) -> FrozenSet[str]:
        """Ensemble des variables."""
        return self._variables

    @property
    def terminals(self) -> FrozenSet[str]:
        """Alphabet des terminaux."""
        return self._terminals

    @property
    def start(self) -> str:
        """Variable de départ."""
        return self._start

    @property
    def productions(self) -> Dict[str, FrozenSet[Production]]:
        """Copie de la table ``variable -> ensemble de règles``."""
        return dict(self._productions)

    def __eq__(self, other) -> bool:
        return isinstance(other, RegularGrammar) and (
            (self._start, self._terminals, self._productions)
            == (other._start, other._terminals, other._productions)
        )

    def __hash__(self) -> int:
        return hash((self._start, self._terminals, frozenset(self._productions.items())))

    def __str__(self) -> str:
        order = [self._start] + sorted(self._variables - {self._start})
        lines = []
        for head in order:
            bodies = sorted(format_production(p) for p in self._productions[head])
            lines.append(f"{head} -> {' | '.join(bodies)}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"RegularGrammar({str(self)!r})"

    # ------------------------------------------------------------------
    # 55. Grammaire -> automate
    # ------------------------------------------------------------------
    def to_nfa(self):
        """Automate fini équivalent (``ExtendedNFA``).

        Un état par variable plus un état final unique ``"FIN"`` : la règle
        ``A → a1…ak B`` devient un chemin ``A -a1-> … -ak-> B`` (états
        intermédiaires ajoutés) ; ``A → w`` mène à ``FIN`` ; ``A → ε`` est
        une ε-transition vers ``FIN`` ; ``A → B`` une ε-transition vers ``B``.

        Complexité : O(taille de la grammaire).
        """
        from .fa.mixins.langages import make_nfa

        final = "FIN"
        while final in self._variables:
            final += "_"
        moves: Dict[object, Dict[str, set]] = {v: {} for v in self._variables}
        moves[final] = {}
        for head, rules in self._productions.items():
            for word, variable in rules:
                target = variable if variable is not None else final
                current = head
                if not word:
                    moves[current].setdefault("", set()).add(target)
                    continue
                for index, letter in enumerate(word):
                    if index == len(word) - 1:
                        nxt = target
                    else:
                        nxt = ("milieu", head, word, variable, index)
                        moves.setdefault(nxt, {})
                    moves[current].setdefault(letter, set()).add(nxt)
                    current = nxt
        return make_nfa(self._terminals, moves, self._start, {final})

    def to_dfa(self):
        """DFA minimal complet du langage engendré.

        Complexité : exponentielle au pire (déterminisation).
        """
        return self.to_nfa().determinize().minimize()

    def to_regex(self):
        """Expression régulière du langage engendré (lemme d'Arden).

        Complexité : O(n³) opérations sur les expressions.
        """
        return self.to_nfa().regex_by_arden()

    # ------------------------------------------------------------------
    # 56. Dérivations et arbres de dérivation
    # ------------------------------------------------------------------
    def derivation_steps(self, word: str) -> Optional[List[Tuple[str, Production]]]:
        """Plus courte dérivation de ``word`` : liste de ``(variable, règle)``.

        Recherche en largeur sur les couples (variable, position dans le mot).
        Retourne ``None`` si ``word`` n'est pas engendré.

        Complexité : O(|word| × |variables| × |règles|).
        """
        start = (self._start, 0)
        parent: Dict[Tuple[str, int], Optional[Tuple[Tuple[str, int], Production]]] = {start: None}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            variable, position = node
            for rule in sorted(self._productions[variable], key=lambda r: (r[1] is None, r)):
                text, target = rule
                if not word.startswith(text, position):
                    continue
                end = position + len(text)
                if target is None:
                    if end == len(word):
                        steps = [(variable, rule)]
                        while parent[node] is not None:
                            node, previous = parent[node][0], parent[node][1]
                            steps.append((node[0], previous))
                        return list(reversed(steps))
                    continue
                child = (target, end)
                if child not in parent:
                    parent[child] = (node, rule)
                    queue.append(child)
        return None

    def generates(self, word: str) -> bool:
        """Indique si ``word`` appartient au langage de la grammaire.

        Complexité : O(|word| × |variables| × |règles|).
        """
        return self.derivation_steps(word) is not None

    def derivation(self, word: str) -> Optional[List[str]]:
        """Dérivation gauche : formes de phrase successives de ``S`` à ``word``.

        Exemple : ``["S", "aS", "abA", "abb"]``. ``None`` si ``word`` n'est
        pas engendré.

        Complexité : O(|word| × |variables| × |règles|).
        """
        steps = self.derivation_steps(word)
        if steps is None:
            return None
        forms, prefix = [self._start], ""
        for _, (text, target) in steps:
            prefix += text
            forms.append(prefix + (target or ""))
        return forms

    def derivation_tree(self, word: str) -> Optional[Tree]:
        """Arbre de dérivation de ``word`` (``None`` si non engendré).

        Chaque nœud interne est une variable dont les fils sont les terminaux
        de la règle puis, s'il y en a une, la variable suivante ; une règle
        ``A → ε`` a pour unique fils la feuille ``ε``.

        Complexité : O(|word| × |variables| × |règles|).
        """
        steps = self.derivation_steps(word)
        if steps is None:
            return None
        tree: Optional[Tree] = None
        for variable, (text, target) in reversed(steps):
            children = [Tree(c) for c in text]
            if target is not None:
                children.append(tree)
            elif not text:
                children.append(Tree("ε"))
            tree = Tree(variable, tuple(children))
        return tree

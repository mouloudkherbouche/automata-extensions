"""Mixin « automate → expression régulière ».

Deux méthodes classiques pour obtenir une expression régulière à partir d'un
DFA ou d'un NFA (ε-transitions comprises) :

- **élimination d'états** (items 39 et 53) : on ajoute un état initial et un
  état final frais, puis on supprime les états un à un en recollant les
  chemins qui les traversent (``p --r1--> s --r2--> q`` avec boucle
  ``s --r--> s`` devient ``p --r1 r* r2--> q``) ;
- **lemme d'Arden** (items 54 et 57) : on écrit le système d'équations
  ``X_q = Σ a·X_p + [q final]·ε`` et on le résout par substitution, en
  appliquant ``X = A·X | B  ⇒  X = A*·B``.

Les expressions renvoyées sont des objets ``Regex`` (voir
``automata_extensions.regex``), simplifiées à la construction.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from ...regex import EMPTY, EPSILON, Regex, concat, star, symbol, union
from .operations import fresh_state

Equation = Tuple[Dict[object, Regex], Regex]  # (coefficients, terme constant)
System = Dict[object, Equation]


def _label(sym: str) -> Regex:
    """Étiquette d'une transition : ε pour ``''``, sinon le symbole."""
    return EPSILON if sym == "" else symbol(sym)


def solve_equation_system(system: System, order: Optional[Sequence] = None) -> Dict[object, Regex]:
    """Résout un système ``X_q = Σ c_{q,p} X_p | b_q`` par le lemme d'Arden.

    Pour chaque inconnue ``X_i`` de ``order`` : on applique Arden à son
    équation (``X_i = A X_i | B`` devient ``X_i = A* B``), puis on remplace
    ``X_i`` dans toutes les autres équations. À la fin, chaque équation est
    réduite à une constante : c'est la solution (la plus petite).

    Complexité : O(n³) opérations sur les expressions pour n inconnues
    (la taille des expressions peut croître exponentiellement).
    """
    equations: System = {q: (dict(coefs), const) for q, (coefs, const) in system.items()}
    for i in (order if order is not None else list(equations)):
        coefs_i, const_i = equations[i]
        loop = coefs_i.pop(i, EMPTY)
        factor = star(loop)
        coefs_i = {p: concat(factor, c) for p, c in coefs_i.items()}
        const_i = concat(factor, const_i)
        equations[i] = (coefs_i, const_i)
        for j, (coefs_j, const_j) in list(equations.items()):
            if j == i or i not in coefs_j:
                continue
            coefs_j = dict(coefs_j)
            head = coefs_j.pop(i)
            for p, c in coefs_i.items():
                coefs_j[p] = union(coefs_j.get(p, EMPTY), concat(head, c))
            equations[j] = (coefs_j, union(const_j, concat(head, const_i)))
    return {q: const for q, (coefs, const) in equations.items()}


class ExpressionMixin:
    """Conversion automate → expression régulière."""

    # ------------------------------------------------------------------
    # Élimination d'états
    # ------------------------------------------------------------------
    def state_elimination_steps(self, order: Optional[Sequence] = None) -> List[Tuple[object, Dict[Tuple[object, object], Regex]]]:
        """Étapes de l'élimination d'états.

        Retourne une liste de couples ``(état éliminé, étiquettes)`` ;
        ``étiquettes`` associe ``(source, cible)`` à l'expression de l'arc
        après l'élimination. Le premier élément (état ``None``) donne le
        graphe de départ, avec un état initial ``"ini"`` et un état final
        ``"fin"`` ajoutés (noms modifiés s'ils existent déjà).

        ``order`` donne l'ordre d'élimination (par défaut : ordre trié des
        états). Il doit contenir chaque état exactement une fois.

        Complexité : O(n³) opérations sur les expressions.
        """
        self._require_simple()
        states = self._ordered_states()
        order = list(order) if order is not None else states
        if sorted(order, key=repr) != states:
            raise ValueError("`order` doit contenir chaque état exactement une fois.")
        start = fresh_state("ini", self.states)
        end = fresh_state("fin", self.states | {start})
        labels: Dict[Tuple[object, object], Regex] = {}

        def add(src, dst, regex):
            labels[(src, dst)] = union(labels.get((src, dst), EMPTY), regex)

        for src, sym, dst in self._edges():
            add(src, dst, _label(sym))
        add(start, self._start(), EPSILON)
        for final in self._finals():
            add(final, end, EPSILON)
        steps = [(None, dict(labels))]
        for gone in order:
            loop = star(labels.pop((gone, gone), EMPTY))
            incoming = [(p, r) for (p, q), r in labels.items() if q == gone]
            outgoing = [(q, r) for (p, q), r in labels.items() if p == gone]
            for key in [k for k in labels if gone in k]:
                del labels[key]
            for p, r_in in incoming:
                for q, r_out in outgoing:
                    add(p, q, concat(concat(r_in, loop), r_out))
            steps.append((gone, dict(labels)))
        return steps

    def regex_by_state_elimination(self, order: Optional[Sequence] = None) -> Regex:
        """Expression régulière de ``L(self)`` par élimination d'états.

        Fonctionne pour un DFA et pour un NFA avec ε-transitions.

        Exemple : le DFA des mots avec un nombre pair de ``a`` donne une
        expression équivalente à ``b*(ab*ab*)*``.

        Complexité : O(n³) opérations sur les expressions ; la taille du
        résultat peut être exponentielle dans le pire cas.
        """
        final_labels = self.state_elimination_steps(order)[-1][1]
        # Les noms ajoutés sont déterministes : voir state_elimination_steps.
        start = fresh_state("ini", self.states)
        end = fresh_state("fin", self.states | {start})
        return final_labels.get((start, end), EMPTY)

    # ------------------------------------------------------------------
    # Lemme d'Arden
    # ------------------------------------------------------------------
    def equation_system(self) -> System:
        """Système d'équations de l'automate.

        Pour chaque état ``q`` : ``X_q = Σ_{(q,a,p)} a·X_p | b_q`` avec
        ``b_q = ε`` si ``q`` est final et ``∅`` sinon. ``X_q`` est le langage
        reconnu à partir de ``q``. Retourne ``{q: (coefficients, constante)}``
        où ``coefficients[p]`` est l'union des étiquettes des arcs ``q → p``.

        Complexité : O(|Q| + |δ|).
        """
        self._require_simple()
        system: System = {q: ({}, EMPTY) for q in self.states}
        for src, sym, dst in self._edges():
            coefs, const = system[src]
            coefs[dst] = union(coefs.get(dst, EMPTY), _label(sym))
        for final in self._finals():
            coefs, _ = system[final]
            system[final] = (coefs, EPSILON)
        return system

    def regex_by_arden(self, order: Optional[Sequence] = None) -> Regex:
        """Expression régulière de ``L(self)`` en résolvant le système
        d'équations avec le lemme d'Arden (``X = A X | B ⇒ X = A* B``).

        ``order`` : ordre de résolution des inconnues (par défaut l'ordre
        trié des états).

        Complexité : O(n³) opérations sur les expressions.
        """
        solution = solve_equation_system(
            self.equation_system(),
            list(order) if order is not None else self._ordered_states(),
        )
        return solution[self._start()]

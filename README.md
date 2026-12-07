# automata-extensions

Extension pédagogique de la bibliothèque Python
[automata-lib](https://github.com/caleb531/automata) (version **9.2.0**) :
une soixantaine d'algorithmes sur les automates finis, les expressions
régulières et les grammaires régulières, écrits pour être **lisibles**,
**composables** et **testés**.

Projet réalisé par **Mouloud Kherbouche** (L2 Informatique, Université Grenoble
Alpes) pour le cours **INF 352**.

## Sommaire

1. [Présentation](#présentation)
2. [Fonctionnalités](#fonctionnalités)
3. [Installation](#installation)
4. [Utilisation](#utilisation)
5. [Structure du projet](#structure-du-projet)
6. [Tests](#tests)
7. [Licence et attribution](#licence-et-attribution)

## Présentation

`automata-lib` fournit les classes `DFA`, `NFA` et `GNFA`. Ce projet **ne
modifie jamais** cette bibliothèque : il l'étend par **héritage** et par
**mixins**.

```
ExtendedDFA  = ExtendedFA + DFA     (automate déterministe)
ExtendedNFA  = ExtendedFA + NFA     (automate non déterministe, avec ε)
ExtendedGNFA = ExtendedFA + GNFA
```

Principes de conception :

- **Immuabilité** : une méthode ne modifie jamais l'automate ; elle retourne
  un nouvel automate (ou une valeur).
- **Composition** : les méthodes s'enchaînent, par exemple
  `dfa.trim().minimize()` ou `nfa.determinize().minimize()`.
- **Écrit une fois** : les algorithmes travaillent sur une « vue en graphe »
  commune et fonctionnent donc pour les DFA et les NFA.
- **Aucun conflit de noms** avec la bibliothèque (par exemple `complemented`
  et non `complement`, `language_union` et non `union`) ; le test
  `tests/test_no_shadowing.py` le vérifie automatiquement.
- **Documentation** : chaque méthode a une docstring en français avec sa
  complexité.

## Fonctionnalités

| Domaine | Méthodes principales |
|---|---|
| **Analyse du graphe** | `direct_successors`, `direct_predecessors`, `reachable_from`, `dfs_recursive`, `dfs_iterative`, `bfs_order`, `strongly_connected_components`, `has_cycle`, `has_cycle_from` |
| **Accessibilité** | `accessible_states`, `coaccessible_states`, `useful_states`, `trim`, `is_trim`, `induced_subautomaton` |
| **Langage vide / infini** | `is_empty`, `is_infinite`, `is_finite`, `is_universal` |
| **Simulation** | `accepts_word`, `trace`, `run`, `epsilon_closure`, `epsilon_closure_of` |
| **Propriétés** | `is_deterministic`, `is_complete`, `complete`, `complemented`, `is_prefix_closed`, `largest_prefix_closed_sublanguage` |
| **Opérations sur les automates** | `product` (règles `and`, `or`, `diff`, `xor`), `mirror` |
| **Comparaison** | `language_subset`, `language_equals`, `is_equivalent`, `language_disjoint`, `distinguishing_word`, `isomorphism`, `is_isomorphic` |
| **Conversions** | `determinize` (sous-ensembles), `remove_epsilon_transitions`, `relabeled` |
| **Minimisation** | `distinguishable_pairs`, `equivalence_classes`, `is_minimal`, `minimize` |
| **Opérations sur les langages** | `language_union`, `language_intersection`, `language_difference`, `language_concatenation`, `language_star`, `left_quotient_by_word`, `right_quotient_by_word` |
| **Expressions régulières** (`automata_extensions.regex`) | `Regex.parse`, `nullable`, `derivative`, `derivative_word`, `matches`, `to_nfa` (Thompson), `brzozowski_automaton`, `arden_lemma` |
| **Automate → expression** | `regex_by_state_elimination`, `state_elimination_steps`, `equation_system`, `regex_by_arden` |
| **Grammaires** (`automata_extensions.grammar`) | `to_grammar`, `RegularGrammar.from_text`, `to_nfa`, `to_dfa`, `to_regex`, `derivation`, `derivation_tree`, `generates` |
| **Myhill-Nerode** | `residual_automaton`, `nerode_index`, `nerode_representatives`, `nerode_equivalent`, `residual_of`, `nerode_classes` |
| **Morphismes** (`automata_extensions.morphism`) | `Morphism.apply`, `compose`, `image`, `inverse_image` |
| **Monoïde syntaxique** | `syntactic_monoid`, `multiply`, `multiplication_table`, `idempotents`, `zero`, `is_aperiodic` |
| **Visualisation** | `to_dot`, `to_svg`, `to_tikz`, `render`, `save`, affichage automatique dans Jupyter |

La documentation détaillée (PDF) donne, pour chaque méthode, un exemple
minimal à copier-coller.

## Installation

Prérequis :

- **Python 3.9 ou plus récent** (développé et testé avec Python 3.12) ;
- **automata-lib 9.2.0** exactement (installée automatiquement) ;
- facultatif : [Graphviz](https://graphviz.org/download/) pour exporter en PNG
  ou PDF avec `render`. Les exports DOT, SVG et TikZ n'en ont pas besoin.

```bash
git clone https://github.com/mouloudkherbouche/automata-extensions.git
cd automata-extensions
python -m venv .venv
```

Activer l'environnement virtuel :

```bash
# Windows (PowerShell)
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate
```

Puis installer les dépendances et le paquet en mode éditable :

```bash
pip install -r requirements.txt
pip install -e .
python -m pytest
```

## Utilisation

### Construire et analyser un automate

```python
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"q0", "q1", "q2", "q3"},
    input_symbols={"a", "b"},
    transitions={
        "q0": {"a": "q1", "b": "q0"},
        "q1": {"a": "q2", "b": "q1"},
        "q2": {"a": "q0", "b": "q2"},
        "q3": {"a": "q3", "b": "q3"},          # état inaccessible
    },
    initial_state="q0",
    final_states={"q0"},
)

print(dfa.accessible_states())      # frozenset({'q0', 'q1', 'q2'})
print(dfa.trim().states)            # sans l'état inaccessible q3
print(dfa.accepts_word("aaab"))     # True : trois « a »
print(dfa.run("aab"))               # q0 → q1 → q2 → q2 → reject
```

### Enchaîner les opérations

```python
minimal = dfa.trim().minimize()
print(len(minimal.states))          # 3
print(minimal.is_minimal())         # True
```

### Comparer deux automates

```python
a = dfa.minimize()
b = dfa.trim().minimize()
print(a.language_equals(b))         # True
print(a.is_isomorphic(b))           # True
```

### Expressions régulières

```python
from automata_extensions.regex import Regex

r = Regex.parse("(a|b)*ab")
print(r.derivative("a"))                   # b|(a|b)*ab
print(r.matches("aab"))                    # True
nfa = r.to_nfa()                           # construction de Thompson
dfa = r.brzozowski_automaton()             # automate des dérivées
print(dfa.regex_by_state_elimination())    # automate → expression
print(dfa.regex_by_arden())                # même chose avec le lemme d'Arden
```

### Grammaires, Myhill-Nerode, monoïde syntaxique

```python
from automata_extensions.grammar import RegularGrammar

g = RegularGrammar.from_text("""
S -> aS | bA | ε
A -> bA | a
""")
print(g.derivation("aba"))                 # ['S', 'aS', 'abA', 'aba']
print(g.derivation_tree("aba").to_text())  # arbre de dérivation

automaton = g.to_dfa()
print(automaton.residual_automaton().states)
print(automaton.nerode_index())
print(automaton.syntactic_monoid().size)
```

### Visualiser

```python
print(dfa.to_dot())               # description Graphviz
dfa.save("automate.svg")          # SVG (aucun logiciel requis)
dfa.save("automate.tex")          # TikZ pour LaTeX
dfa                               # dans Jupyter : dessin automatique
```

Un notebook de démonstration est fourni dans `notebooks/`.

## Structure du projet

```
automata_extensions/
├── regex.py            expressions régulières, dérivées, Thompson, Brzozowski
├── grammar.py          grammaires régulières, dérivations, arbres
├── morphism.py         morphismes : image et image réciproque
├── monoid.py           monoïde syntaxique
└── fa/
    ├── base.py         ExtendedFA : vue en graphe commune
    ├── dfa.py nfa.py gnfa.py
    └── mixins/         un mixin par famille d'algorithmes
tests/                  tests pytest (un fichier par mixin)
notebooks/              démonstration
```

## Tests

```bash
python -m pytest
```

Environ 370 tests vérifient chaque algorithme (cas limites inclus), la
cohérence entre algorithmes (par exemple minimisation par tableau et par
partition) et l'absence de conflit de noms avec automata-lib. Le test de
`render` est ignoré si Graphviz n'est pas installé.

## Licence et attribution

Ce projet est distribué sous licence **MIT** (voir [LICENSE](LICENSE)).

Il est construit au-dessus de **automata-lib**, bibliothèque de Caleb Evans
et de ses contributeurs, elle aussi sous licence MIT :
<https://github.com/caleb531/automata>. Le code de automata-lib n'est ni
copié ni modifié ; il est installé comme dépendance (version 9.2.0) et
étendu par héritage.

Références utilisées pour les algorithmes : Hopcroft, Motwani & Ullman,
*Introduction to Automata Theory, Languages, and Computation* ;
Sipser, *Introduction to the Theory of Computation* ; Brzozowski (1964).

"""Exemples minimaux de la documentation : un exemple copiable-collable par
classe et par méthode.

Chaque entrée de ``EXEMPLES`` est ``(section, nom, préambules, corps)`` :
le code affiché dans le PDF est ``préambules + corps`` ; il est exécuté tel
quel par ``generer_documentation.py`` et par ``tests/test_documentation.py``,
donc tous les exemples du PDF fonctionnent.
"""

PREAMBULES = {
    "dfa": '''from automata_extensions.fa import ExtendedDFA

# DFA : mots sur {a, b} avec un nombre pair de « a »
dfa = ExtendedDFA(
    states={"e", "o"}, input_symbols={"a", "b"},
    transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "o"}},
    initial_state="e", final_states={"e"},
)
''',
    "autre": '''from automata_extensions.fa import ExtendedDFA

# DFA : nombre de « a » multiple de 3
autre = ExtendedDFA(
    states={"0", "1", "2"}, input_symbols={"a", "b"},
    transitions={"0": {"a": "1", "b": "0"}, "1": {"a": "2", "b": "1"},
                 "2": {"a": "0", "b": "2"}},
    initial_state="0", final_states={"0"},
)
''',
    "partiel": '''from automata_extensions.fa import ExtendedDFA

# DFA partiel : q0 -a-> q1 -b-> q2, boucle « a » sur q2
partiel = ExtendedDFA(
    states={"q0", "q1", "q2"}, input_symbols={"a", "b"},
    transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {"a": "q2"}},
    initial_state="q0", final_states={"q2"}, allow_partial=True,
)
''',
    "redondant": '''from automata_extensions.fa import ExtendedDFA

# DFA non minimal (4 états) : nombre de « a » congru à 0 ou 2 modulo 4
redondant = ExtendedDFA(
    states={"s0", "s1", "s2", "s3"}, input_symbols={"a", "b"},
    transitions={"s0": {"a": "s1", "b": "s0"}, "s1": {"a": "s2", "b": "s1"},
                 "s2": {"a": "s3", "b": "s2"}, "s3": {"a": "s0", "b": "s3"}},
    initial_state="s0", final_states={"s0", "s2"},
)
''',
    "nfa": '''from automata_extensions.fa import ExtendedNFA

# NFA avec ε-transition ('' désigne ε) : a* b
nfa = ExtendedNFA(
    states={"q0", "q1", "q2"}, input_symbols={"a", "b"},
    transitions={"q0": {"": {"q1"}, "a": {"q0"}}, "q1": {"b": {"q2"}}, "q2": {}},
    initial_state="q0", final_states={"q2"},
)
''',
    "nfa_ab": '''from automata_extensions.fa import ExtendedNFA

# NFA : mots qui se terminent par « ab »
nfa_ab = ExtendedNFA(
    states={"q0", "q1", "q2"}, input_symbols={"a", "b"},
    transitions={"q0": {"a": {"q0", "q1"}, "b": {"q0"}}, "q1": {"b": {"q2"}}, "q2": {}},
    initial_state="q0", final_states={"q2"},
)
''',
    "regex": "from automata_extensions.regex import Regex\n\nr = Regex.parse(\"(a|b)*ab\")\n",
    "grammaire": '''from automata_extensions.grammar import RegularGrammar

g = RegularGrammar.from_text("""
S -> aS | bA | ε
A -> bA | a
""")
''',
    "morphisme": 'from automata_extensions.morphism import Morphism\n\nh = Morphism({"a": "01", "b": "1"})\n',
    "monoide": "monoide = dfa.syntactic_monoid()\n",
}

D, A2, P, R, N, NA, RX, G, M, MO = (
    "dfa", "autre", "partiel", "redondant", "nfa", "nfa_ab", "regex", "grammaire", "morphisme", "monoide",
)


def e(section, nom, preambules, corps):
    return (section, nom, tuple(preambules), corps.strip("\n") + "\n")


EXEMPLES = [
    # ------------------------------------------------------------------
    e("Construction", "ExtendedDFA", [], '''
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"q0", "q1"}, input_symbols={"a", "b"},
    transitions={"q0": {"a": "q1", "b": "q0"}, "q1": {"a": "q1", "b": "q0"}},
    initial_state="q0", final_states={"q1"},
)
print(dfa.accepts_word("ba"))  # True : se termine par a
'''),
    e("Construction", "ExtendedDFA.from_dfa", [], '''
from automata.fa.dfa import DFA
from automata_extensions.fa import ExtendedDFA

simple = DFA(
    states={"q0", "q1"}, input_symbols={"a"},
    transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}},
    initial_state="q0", final_states={"q1"},
)
dfa = ExtendedDFA.from_dfa(simple)
print(dfa.is_complete())
'''),
    e("Construction", "ExtendedNFA", [], '''
from automata_extensions.fa import ExtendedNFA

nfa = ExtendedNFA(
    states={"q0", "q1"}, input_symbols={"a"},
    transitions={"q0": {"": {"q1"}}, "q1": {"a": {"q1"}}},
    initial_state="q0", final_states={"q1"},
)
print(nfa.accepts_word("aa"))
'''),
    e("Construction", "ExtendedNFA.from_nfa", [], '''
from automata.fa.nfa import NFA
from automata_extensions.fa import ExtendedNFA

simple = NFA(
    states={"q0", "q1"}, input_symbols={"a"},
    transitions={"q0": {"a": {"q0", "q1"}}, "q1": {}},
    initial_state="q0", final_states={"q1"},
)
nfa = ExtendedNFA.from_nfa(simple)
print(nfa.is_deterministic())
'''),
    # ------------------------------------------------------------------
    e("Analyse du graphe", "direct_successors", [P], 'print(partiel.direct_successors("q0"))'),
    e("Analyse du graphe", "direct_predecessors", [P], 'print(partiel.direct_predecessors("q2"))'),
    e("Analyse du graphe", "reachable_from", [P], 'print(sorted(partiel.reachable_from("q1")))'),
    e("Analyse du graphe", "dfs_recursive", [P], 'print(partiel.dfs_recursive())'),
    e("Analyse du graphe", "dfs_iterative", [P], 'print(partiel.dfs_iterative("q1"))'),
    e("Analyse du graphe", "bfs_order", [P], 'print(partiel.bfs_order())'),
    e("Analyse du graphe", "strongly_connected_components", [P], 'print(sorted(map(sorted, partiel.strongly_connected_components())))'),
    e("Analyse du graphe", "has_cycle", [P], 'print(partiel.has_cycle())  # boucle sur q2'),
    e("Analyse du graphe", "has_cycle_from", [P], 'print(partiel.has_cycle_from("q0"), partiel.has_cycle_from("q1"))'),
    e("Accessibilité et émondage", "accessible_states", [P], 'print(sorted(partiel.accessible_states()))'),
    e("Accessibilité et émondage", "is_accessible_state", [P], 'print(partiel.is_accessible_state("q2"))'),
    e("Accessibilité et émondage", "coaccessible_states", [P], 'print(sorted(partiel.coaccessible_states()))'),
    e("Accessibilité et émondage", "is_coaccessible_state", [P], 'print(partiel.is_coaccessible_state("q0"))'),
    e("Accessibilité et émondage", "useful_states", [P], 'print(sorted(partiel.useful_states()))'),
    e("Accessibilité et émondage", "trim", [P], '''
avec_puits = partiel.complete()          # ajoute un état puits
emonde = avec_puits.trim()               # le supprime
print(sorted(avec_puits.states), "->", sorted(emonde.states))
'''),
    e("Accessibilité et émondage", "is_trim", [P], 'print(partiel.is_trim(), partiel.complete().is_trim())'),
    e("Accessibilité et émondage", "induced_subautomaton", [P], '''
sous = partiel.induced_subautomaton({"q0", "q1"})
print(sorted(sous.states), sous.accepts_word("ab"))
'''),
    e("Langage vide ou infini", "is_empty", [P], 'print(partiel.is_empty())'),
    e("Langage vide ou infini", "is_infinite", [P], 'print(partiel.is_infinite())  # ab a*'),
    e("Langage vide ou infini", "is_finite", [P], 'print(partiel.is_finite())'),
    # ------------------------------------------------------------------
    e("Simulation", "epsilon_closure", [N], 'print(sorted(nfa.epsilon_closure({"q0"})))'),
    e("Simulation", "epsilon_closure_of", [N], 'print(sorted(nfa.epsilon_closure_of("q0")))'),
    e("Simulation", "trace", [N], 'print(nfa.trace("ab"))'),
    e("Simulation", "accepts_word", [D], 'print(dfa.accepts_word("abab"), dfa.accepts_word("ab"))'),
    e("Simulation", "run", [D], 'print(dfa.run("aab"))'),
    # ------------------------------------------------------------------
    e("Propriétés et opérations de base", "is_deterministic", [N, D], 'print(nfa.is_deterministic(), dfa.is_deterministic())'),
    e("Propriétés et opérations de base", "is_complete", [P], 'print(partiel.is_complete(), partiel.complete().is_complete())'),
    e("Propriétés et opérations de base", "complete", [P], '''
complet = partiel.complete(sink_name="puits")
print(sorted(complet.states))
'''),
    e("Propriétés et opérations de base", "complemented", [D], '''
c = dfa.complemented()
print(dfa.accepts_word("a"), c.accepts_word("a"))
'''),
    e("Propriétés et opérations de base", "product", [D, A2], '''
p = dfa.product(autre, accept="and")   # « and », « or », « diff » ou « xor »
print(p.accepts_word("aaaaaa"), p.accepts_word("aaa"))
'''),
    e("Propriétés et opérations de base", "mirror", [P], '''
miroir = partiel.mirror()
print(miroir.accepts_word("ba"), miroir.accepts_word("ab"))   # mot lu à l'envers
'''),
    e("Propriétés et opérations de base", "is_prefix_closed", [D], 'print(dfa.is_prefix_closed())'),
    e("Propriétés et opérations de base", "largest_prefix_closed_sublanguage", [D], '''
sous = dfa.largest_prefix_closed_sublanguage()
print(sous.accepts_word("bb"), sous.accepts_word("aa"))
'''),
    # ------------------------------------------------------------------
    e("Comparaison d'automates", "language_subset", [D, A2], 'print(dfa.language_subset(autre), dfa.language_subset(dfa.minimize()))'),
    e("Comparaison d'automates", "language_equals", [R], 'print(redondant.language_equals(redondant.minimize()))'),
    e("Comparaison d'automates", "is_equivalent", [R], 'print(redondant.is_equivalent(redondant.minimize()))'),
    e("Comparaison d'automates", "language_disjoint", [D, A2], 'print(dfa.language_disjoint(autre))'),
    e("Comparaison d'automates", "distinguishing_word", [D, A2], 'print(repr(dfa.distinguishing_word(autre)))'),
    e("Comparaison d'automates", "isomorphism", [D], 'print(dfa.isomorphism(dfa.relabeled()))'),
    e("Comparaison d'automates", "is_isomorphic", [D, A2], 'print(dfa.is_isomorphic(dfa.relabeled()), dfa.is_isomorphic(autre))'),
    # ------------------------------------------------------------------
    e("Conversions", "determinize", [NA], '''
dfa = nfa_ab.determinize().relabeled()
print(len(dfa.states), dfa.accepts_word("bab"))
'''),
    e("Conversions", "to_dfa", [N], 'print(nfa.to_dfa().is_deterministic())'),
    e("Conversions", "remove_epsilon_transitions", [N], '''
sans = nfa.remove_epsilon_transitions()
print([t for t in sans._edges() if t[1] == ""], sans.accepts_word("aab"))
'''),
    e("Conversions", "relabeled", [D], 'print(sorted(dfa.relabeled(prefix="s").states))'),
    e("Conversions", "is_universal", [D], 'print(dfa.is_universal(), dfa.language_union(dfa.complemented()).is_universal())'),
    # ------------------------------------------------------------------
    e("Minimisation", "distinguishable_pairs", [R], 'print(sorted(map(sorted, redondant.distinguishable_pairs())))'),
    e("Minimisation", "equivalence_classes", [R], 'print(sorted(map(sorted, redondant.equivalence_classes())))'),
    e("Minimisation", "is_minimal", [R], 'print(redondant.is_minimal(), redondant.minimize().is_minimal())'),
    e("Minimisation", "minimize", [R], '''
minimal = redondant.minimize()
print(len(redondant.states), "->", len(minimal.states))
'''),
    # ------------------------------------------------------------------
    e("Opérations sur les langages", "language_union", [D, A2], 'print(dfa.language_union(autre).accepts_word("aaa"))'),
    e("Opérations sur les langages", "language_intersection", [D, A2], 'print(dfa.language_intersection(autre).accepts_word("aaaaaa"))'),
    e("Opérations sur les langages", "language_difference", [D, A2], 'print(dfa.language_difference(autre).accepts_word("aaaaaa"), dfa.language_difference(autre).accepts_word("aa"))'),
    e("Opérations sur les langages", "language_concatenation", [D, A2], 'print(dfa.language_concatenation(autre).accepts_word("aaa"))'),
    e("Opérations sur les langages", "language_star", [A2], 'print(autre.language_star().accepts_word("aaabaaa"))'),
    e("Opérations sur les langages", "left_quotient_by_word", [D], '''
q = dfa.left_quotient_by_word("a")        # {w | aw ∈ L}
print(q.accepts_word("a"), q.accepts_word(""))
'''),
    e("Opérations sur les langages", "right_quotient_by_word", [D], '''
q = dfa.right_quotient_by_word("a")       # {w | wa ∈ L}
print(q.accepts_word("a"), q.accepts_word(""))
'''),
    # ------------------------------------------------------------------
    e("Automate vers expression régulière", "state_elimination_steps", [D], '''
for etat, arcs in dfa.state_elimination_steps():
    print(etat, {k: str(v) for k, v in arcs.items()})
'''),
    e("Automate vers expression régulière", "regex_by_state_elimination", [D], 'print(dfa.regex_by_state_elimination())'),
    e("Automate vers expression régulière", "equation_system", [D], '''
for etat, (coefs, const) in dfa.equation_system().items():
    print(etat, {k: str(v) for k, v in coefs.items()}, str(const))
'''),
    e("Automate vers expression régulière", "regex_by_arden", [D], 'print(dfa.regex_by_arden())'),
    # ------------------------------------------------------------------
    e("Grammaires, Myhill-Nerode, monoïde", "to_grammar", [D], 'print(dfa.to_grammar())'),
    e("Grammaires, Myhill-Nerode, monoïde", "residual_automaton", [R], 'print(sorted(redondant.residual_automaton().states))'),
    e("Grammaires, Myhill-Nerode, monoïde", "nerode_representatives", [A2], 'print(autre.nerode_representatives())'),
    e("Grammaires, Myhill-Nerode, monoïde", "nerode_index", [R], 'print(redondant.nerode_index())'),
    e("Grammaires, Myhill-Nerode, monoïde", "residual_of", [A2], 'print(repr(autre.residual_of("aaaa")))'),
    e("Grammaires, Myhill-Nerode, monoïde", "nerode_equivalent", [A2], 'print(autre.nerode_equivalent("aaa", ""), autre.nerode_equivalent("a", "aa"))'),
    e("Grammaires, Myhill-Nerode, monoïde", "nerode_classes", [A2], '''
for rep, expr in autre.nerode_classes().items():
    print(repr(rep), "->", expr)
'''),
    e("Grammaires, Myhill-Nerode, monoïde", "syntactic_monoid", [D], '''
monoide = dfa.syntactic_monoid()
print(monoide.size, monoide.elements)
'''),
    # ------------------------------------------------------------------
    e("Visualisation", "to_dot", [D], 'print(dfa.to_dot())'),
    e("Visualisation", "to_svg", [D], 'print(dfa.to_svg()[:120], "...")'),
    e("Visualisation", "to_tikz", [D], 'print(dfa.to_tikz()[:200], "...")'),
    e("Visualisation", "render", [D], '''
try:
    print(dfa.render("automate.png"))     # nécessite Graphviz (commande « dot »)
except RuntimeError as erreur:
    print("Graphviz absent :", str(erreur)[:40], "...")
'''),
    e("Visualisation", "save", [D], '''
print(dfa.save("automate.svg"))           # .svg, .dot, .tex, .png ou .pdf
'''),
    # ------------------------------------------------------------------
    e("Expressions régulières", "Regex.parse", [], 'from automata_extensions.regex import Regex\n\nprint(repr(Regex.parse("a(b|c)*")))'),
    e("Expressions régulières", "Regex.nullable", [RX], 'print(r.nullable(), Regex.parse("a*").nullable())'),
    e("Expressions régulières", "Regex.alphabet", [RX], 'print(sorted(r.alphabet()))'),
    e("Expressions régulières", "Regex.size", [RX], 'print(r.size())'),
    e("Expressions régulières", "Regex.derivative", [RX], 'print(r.derivative("a"), "|", r.derivative("b"))'),
    e("Expressions régulières", "Regex.derivative_word", [RX], 'print(r.derivative_word("ab"))'),
    e("Expressions régulières", "Regex.matches", [RX], 'print(r.matches("aab"), r.matches("aba"))'),
    e("Expressions régulières", "Regex.to_nfa", [RX], '''
nfa = r.to_nfa()                  # construction de Thompson
print(len(nfa.states), nfa.accepts_word("bab"))
'''),
    e("Expressions régulières", "Regex.brzozowski_automaton", [RX], '''
dfa = r.brzozowski_automaton()
print(sorted(dfa.states))
'''),
    e("Expressions régulières", "union", [], '''
from automata_extensions.regex import Regex, union

print(union(Regex.parse("b"), Regex.parse("a|b")))   # normalisée : a|b
'''),
    e("Expressions régulières", "concat", [], '''
from automata_extensions.regex import Regex, concat

print(concat(Regex.parse("ε"), Regex.parse("ab")))   # ε est neutre : ab
'''),
    e("Expressions régulières", "star", [], '''
from automata_extensions.regex import Regex, star

print(star(star(Regex.parse("a"))))                  # (a*)* = a*
'''),
    e("Expressions régulières", "symbol", [], '''
from automata_extensions.regex import symbol

print(symbol("a"))
'''),
    e("Expressions régulières", "union_all", [], '''
from automata_extensions.regex import Regex, union_all

print(union_all(Regex.parse(t) for t in ["c", "a", "b"]))
'''),
    e("Expressions régulières", "word_regex", [], '''
from automata_extensions.regex import word_regex

print(word_regex("abba"))
'''),
    e("Expressions régulières", "arden_lemma", [], '''
from automata_extensions.regex import Regex, arden_lemma

# plus petite solution de X = a X | b
print(arden_lemma(Regex.parse("a"), Regex.parse("b")))
'''),
    # ------------------------------------------------------------------
    e("Grammaires régulières", "RegularGrammar.from_text", [], '''
from automata_extensions.grammar import RegularGrammar

g = RegularGrammar.from_text("S -> aS | b")
print(g)
'''),
    e("Grammaires régulières", "RegularGrammar", [], '''
from automata_extensions.grammar import RegularGrammar

g = RegularGrammar({"S": ["aS", "bA"], "A": ["a", "ε"]}, start="S")
print(g.generates("aba"))
'''),
    e("Grammaires régulières", "RegularGrammar.variables", [G], 'print(sorted(g.variables))'),
    e("Grammaires régulières", "RegularGrammar.terminals", [G], 'print(sorted(g.terminals))'),
    e("Grammaires régulières", "RegularGrammar.start", [G], 'print(g.start)'),
    e("Grammaires régulières", "RegularGrammar.productions", [G], 'print(sorted(g.productions["S"]))'),
    e("Grammaires régulières", "RegularGrammar.to_nfa", [G], 'print(g.to_nfa().accepts_word("aba"))'),
    e("Grammaires régulières", "RegularGrammar.to_dfa", [G], 'print(len(g.to_dfa().states))'),
    e("Grammaires régulières", "RegularGrammar.to_regex", [G], 'print(g.to_regex())'),
    e("Grammaires régulières", "RegularGrammar.derivation_steps", [G], 'print(g.derivation_steps("ba"))'),
    e("Grammaires régulières", "RegularGrammar.generates", [G], 'print(g.generates("aba"), g.generates("bb"))'),
    e("Grammaires régulières", "RegularGrammar.derivation", [G], 'print(g.derivation("aba"))'),
    e("Grammaires régulières", "RegularGrammar.derivation_tree", [G], 'print(g.derivation_tree("ba").to_text())'),
    e("Grammaires régulières", "Tree.yield_word", [G], 'print(g.derivation_tree("aba").yield_word())'),
    e("Grammaires régulières", "Tree.depth", [G], 'print(g.derivation_tree("aba").depth())'),
    e("Grammaires régulières", "Tree.to_text", [G], 'print(g.derivation_tree("aba").to_text())'),
    e("Grammaires régulières", "Tree.to_dot", [G], 'print(g.derivation_tree("ba").to_dot())'),
    # ------------------------------------------------------------------
    e("Morphismes", "Morphism", [], '''
from automata_extensions.morphism import Morphism

h = Morphism({"a": "01", "b": ""})
print(h.apply("abab"))
'''),
    e("Morphismes", "Morphism.images", [M], 'print(h.images)'),
    e("Morphismes", "Morphism.source_alphabet", [M], 'print(sorted(h.source_alphabet))'),
    e("Morphismes", "Morphism.target_alphabet", [M], 'print(sorted(h.target_alphabet))'),
    e("Morphismes", "Morphism.apply", [M], 'print(h.apply("abba"))'),
    e("Morphismes", "Morphism.compose", [M], '''
g = Morphism({"0": "x", "1": "yy"})
print(g.compose(h).images)          # g ∘ h
'''),
    e("Morphismes", "Morphism.is_epsilon_free", [M], 'print(h.is_epsilon_free(), Morphism({"a": ""}).is_epsilon_free())'),
    e("Morphismes", "Morphism.image", [M, D], '''
image = h.image(dfa)                # h(L)
print(image.accepts_word(h.apply("aa")), image.accepts_word("01"))
'''),
    e("Morphismes", "Morphism.inverse_image", [M, RX], '''
dfa = Regex.parse("(01|1)*").brzozowski_automaton({"0", "1"})
inverse = h.inverse_image(dfa)      # h⁻¹(L)
print(inverse.accepts_word("ab"))
'''),
    # ------------------------------------------------------------------
    e("Monoïde syntaxique", "SyntacticMonoid.elements", [D, MO], 'print(monoide.elements)'),
    e("Monoïde syntaxique", "SyntacticMonoid.size", [D, MO], 'print(monoide.size)'),
    e("Monoïde syntaxique", "SyntacticMonoid.identity", [D, MO], 'print(repr(monoide.identity))'),
    e("Monoïde syntaxique", "SyntacticMonoid.element_of", [D, MO], 'print(repr(monoide.element_of("abab")))'),
    e("Monoïde syntaxique", "SyntacticMonoid.multiply", [D, MO], 'print(repr(monoide.multiply("a", "a")))'),
    e("Monoïde syntaxique", "SyntacticMonoid.multiplication_table", [D, MO], 'print(monoide.multiplication_table())'),
    e("Monoïde syntaxique", "SyntacticMonoid.is_commutative", [D, MO], 'print(monoide.is_commutative())'),
    e("Monoïde syntaxique", "SyntacticMonoid.idempotents", [D, MO], 'print(monoide.idempotents())'),
    e("Monoïde syntaxique", "SyntacticMonoid.zero", [D, MO], 'print(monoide.zero())'),
    e("Monoïde syntaxique", "SyntacticMonoid.is_aperiodic", [D, MO], 'print(monoide.is_aperiodic())'),
    e("Monoïde syntaxique", "SyntacticMonoid.accepting_elements", [D, MO], 'print(monoide.accepting_elements())'),
    e("Monoïde syntaxique", "SyntacticMonoid.to_text", [D, MO], 'print(monoide.to_text())'),
]


def code_complet(preambules, corps):
    """Code affiché et exécuté : préambules (sans doublon d'import) + corps."""
    return "\n".join(PREAMBULES[p].rstrip("\n") + "\n" for p in preambules) + ("\n" if preambules else "") + corps


def executer(code):
    """Exécute ``code`` dans un espace de noms neuf et retourne sa sortie."""
    import contextlib
    import io
    import os
    import tempfile

    sortie = io.StringIO()
    ancien = os.getcwd()
    with tempfile.TemporaryDirectory() as dossier:
        os.chdir(dossier)
        try:
            with contextlib.redirect_stdout(sortie):
                exec(compile(code, "<exemple>", "exec"), {"__name__": "__exemple__"})
        finally:
            os.chdir(ancien)
    return sortie.getvalue()

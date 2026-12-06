"""Tests du mixin d'analyse (lot 1)."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


# ----------------------------------------------------------------------
# Successeurs, prédécesseurs, atteignabilité
# ----------------------------------------------------------------------
def test_successors_predecessors(dfa_branches):
    assert dfa_branches.direct_successors("q0") == {"q1", "q2"}
    assert dfa_branches.direct_successors("q3") == frozenset()
    assert dfa_branches.direct_predecessors("q3") == {"q1", "q2"}
    assert dfa_branches.direct_predecessors("q0") == frozenset()


def test_unknown_state_raises(dfa_poly):
    with pytest.raises(ValueError):
        dfa_poly.direct_successors("zzz")
    with pytest.raises(ValueError):
        dfa_poly.reachable_from("zzz")


def test_reachable_from(dfa_garbage):
    assert dfa_garbage.reachable_from("q1") == {"q1", "q2"}
    assert dfa_garbage.reachable_from("q4") == {"q4", "q2"}


# ----------------------------------------------------------------------
# Parcours
# ----------------------------------------------------------------------
def test_dfs_and_bfs_order(dfa_branches):
    assert dfa_branches.dfs_recursive() == ("q0", "q1", "q3", "q2")
    assert dfa_branches.dfs_iterative() == ("q0", "q1", "q3", "q2")
    assert dfa_branches.bfs_order() == ("q0", "q1", "q2", "q3")


def test_dfs_recursive_equals_iterative(dfa_garbage):
    assert dfa_garbage.dfs_recursive() == dfa_garbage.dfs_iterative()


def test_traversal_single_state(dfa_un_etat_boucle):
    assert dfa_un_etat_boucle.dfs_recursive() == ("q0",)
    assert dfa_un_etat_boucle.dfs_iterative() == ("q0",)
    assert dfa_un_etat_boucle.bfs_order() == ("q0",)


# ----------------------------------------------------------------------
# Accessibilité / coaccessibilité / états utiles
# ----------------------------------------------------------------------
def test_accessible_states_poly(dfa_poly):
    assert dfa_poly.accessible_states() == {"q0", "q1", "q2"}


def test_accessible_states_with_unreachable(dfa_garbage):
    assert dfa_garbage.accessible_states() == {"q0", "q1", "q2", "q3"}
    assert dfa_garbage.is_accessible_state("q3")
    assert not dfa_garbage.is_accessible_state("q4")


def test_coaccessible_states_with_sink(dfa_garbage):
    assert dfa_garbage.coaccessible_states() == {"q0", "q1", "q2", "q4"}
    assert dfa_garbage.is_coaccessible_state("q4")
    assert not dfa_garbage.is_coaccessible_state("q3")


def test_useful_states(dfa_garbage):
    assert dfa_garbage.useful_states() == {"q0", "q1", "q2"}


def test_accessible_with_epsilon(nfa_epsilon):
    # q2 n'est atteignable que par une transition epsilon : il faut la suivre.
    assert nfa_epsilon.accessible_states() == {"q0", "q1", "q2", "q3"}
    assert nfa_epsilon.coaccessible_states() == {"q0", "q1", "q3"}


def test_empty_language_has_no_useful_state(dfa_vide):
    assert dfa_vide.useful_states() == frozenset()


# ----------------------------------------------------------------------
# Émondage
# ----------------------------------------------------------------------
def test_trim_removes_useless_states(dfa_garbage):
    trimmed = dfa_garbage.trim()
    assert trimmed.states == {"q0", "q1", "q2"}
    assert trimmed.is_trim()
    assert isinstance(trimmed, ExtendedDFA)


def test_trim_preserves_language(dfa_garbage):
    trimmed = dfa_garbage.trim()
    for word in ["ab", "aab", "aba", "abaa", "aabaa"]:
        assert trimmed.accepts_input(word)
    for word in ["", "a", "b", "abb", "ba"]:
        assert not trimmed.accepts_input(word)


def test_trim_does_not_modify_self(dfa_garbage):
    before = frozenset(dfa_garbage.states)
    trimmed = dfa_garbage.trim()
    assert trimmed is not dfa_garbage
    assert dfa_garbage.states == before
    assert not dfa_garbage.is_trim()


def test_trim_already_trim_automaton(dfa_poly):
    assert dfa_poly.is_trim()
    assert dfa_poly.trim().states == dfa_poly.states


def test_trim_empty_language_keeps_initial_state(dfa_vide):
    trimmed = dfa_vide.trim()
    assert trimmed.states == {"q0"}
    assert trimmed.is_empty()


def test_trim_nfa_drops_epsilon_dead_end(nfa_epsilon):
    trimmed = nfa_epsilon.trim()
    assert isinstance(trimmed, ExtendedNFA)
    assert trimmed.states == {"q0", "q1", "q3"}
    assert trimmed.accepts_input("aab")
    assert not trimmed.accepts_input("b")


def test_is_trim(dfa_garbage, dfa_poly, dfa_un_etat_boucle):
    assert not dfa_garbage.is_trim()
    assert dfa_poly.is_trim()
    assert dfa_un_etat_boucle.is_trim()


def test_trim_is_composable(dfa_garbage):
    assert dfa_garbage.trim().trim().states == {"q0", "q1", "q2"}


# ----------------------------------------------------------------------
# Sous-automate induit
# ----------------------------------------------------------------------
def test_induced_subautomaton(dfa_poly):
    sub = dfa_poly.induced_subautomaton({"q0", "q1"})
    assert sub.states == {"q0", "q1"}
    assert sub.final_states == frozenset()
    assert sub.direct_successors("q1") == frozenset()


def test_induced_subautomaton_needs_initial_state(dfa_poly):
    with pytest.raises(ValueError):
        dfa_poly.induced_subautomaton({"q1", "q2"})


def test_induced_subautomaton_unknown_state(dfa_poly):
    with pytest.raises(ValueError):
        dfa_poly.induced_subautomaton({"q0", "zzz"})


# ----------------------------------------------------------------------
# Composantes fortement connexes
# ----------------------------------------------------------------------
def test_scc_with_cycle(dfa_cycle_inutile):
    assert dfa_cycle_inutile.strongly_connected_components() == {
        frozenset({"q0"}),
        frozenset({"q1", "q2"}),
        frozenset({"q3"}),
    }


def test_scc_acyclic_graph_gives_singletons(dfa_branches):
    comps = dfa_branches.strongly_connected_components()
    assert comps == {frozenset({q}) for q in dfa_branches.states}


def test_scc_single_state(dfa_un_etat_boucle):
    assert dfa_un_etat_boucle.strongly_connected_components() == {
        frozenset({"q0"})
    }


# ----------------------------------------------------------------------
# Cycles
# ----------------------------------------------------------------------
def test_has_cycle(dfa_branches, dfa_cycle_inutile, dfa_un_etat_boucle):
    assert not dfa_branches.has_cycle()
    assert dfa_cycle_inutile.has_cycle()
    assert dfa_un_etat_boucle.has_cycle()  # boucle sur un état


def test_has_cycle_no_transition(dfa_un_etat_sans_boucle):
    assert not dfa_un_etat_sans_boucle.has_cycle()


def test_has_cycle_from(dfa_cycle_inutile):
    assert dfa_cycle_inutile.has_cycle_from("q0")
    assert dfa_cycle_inutile.has_cycle_from("q1")
    assert not dfa_cycle_inutile.has_cycle_from("q3")


# ----------------------------------------------------------------------
# Langage vide / fini / infini
# ----------------------------------------------------------------------
def test_is_empty(dfa_vide, dfa_poly, dfa_un_etat_sans_boucle):
    assert dfa_vide.is_empty()
    assert not dfa_poly.is_empty()
    assert not dfa_un_etat_sans_boucle.is_empty()  # contient epsilon


def test_is_empty_final_state_unreachable():
    dfa = ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )
    assert dfa.is_empty()


def test_is_infinite(dfa_garbage, dfa_poly, dfa_un_etat_boucle):
    assert dfa_garbage.is_infinite()
    assert dfa_poly.is_infinite()
    assert dfa_un_etat_boucle.is_infinite()
    assert not dfa_garbage.is_finite()


def test_is_finite(dfa_branches, dfa_vide, dfa_un_etat_sans_boucle):
    assert dfa_branches.is_finite()
    assert dfa_vide.is_finite()
    assert dfa_un_etat_sans_boucle.is_finite()


def test_cycle_not_useful_gives_finite_language(dfa_cycle_inutile):
    # Le graphe a un cycle, mais il n'est pas coaccessible : L = {b}.
    assert dfa_cycle_inutile.has_cycle()
    assert dfa_cycle_inutile.is_finite()


def test_epsilon_cycle_does_not_make_language_infinite(nfa_cycle_epsilon):
    assert nfa_cycle_epsilon.has_cycle()
    assert nfa_cycle_epsilon.is_finite()


def test_nfa_infinite_language(nfa_epsilon):
    assert nfa_epsilon.is_infinite()  # boucle a sur q0, utile

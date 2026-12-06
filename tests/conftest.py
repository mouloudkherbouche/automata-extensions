"""Automates partagés par les tests (fixtures pytest)."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


@pytest.fixture
def dfa_poly():
    """Exemple du poly : q0 -a-> q1 -b-> q2, boucle a sur q2 (partiel)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {"a": "q2"}},
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_garbage():
    """Langage a+ b a*, avec un état puits accessible (q3) et un état
    inaccessible (q4). Utiles : q0, q1, q2."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3", "q4"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q3"},
            "q1": {"a": "q1", "b": "q2"},
            "q2": {"a": "q2"},
            "q3": {"a": "q3", "b": "q3"},
            "q4": {"a": "q2"},
        },
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_branches():
    """Deux branches qui se rejoignent : q0 -> q1, q2 -> q3 (sans cycle)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q2"},
            "q1": {"a": "q3"},
            "q2": {"a": "q3"},
            "q3": {},
        },
        initial_state="q0",
        final_states={"q3"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_cycle_inutile():
    """Cycle q1 <-> q2 accessible mais non coaccessible. Langage = {b}."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q3"},
            "q1": {"a": "q2"},
            "q2": {"b": "q1"},
            "q3": {},
        },
        initial_state="q0",
        final_states={"q3"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_vide():
    """Aucun état final : langage vide."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states=set(),
    )


@pytest.fixture
def dfa_un_etat_boucle():
    """Un seul état, final, avec une boucle : langage a*."""
    return ExtendedDFA(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}},
        initial_state="q0",
        final_states={"q0"},
    )


@pytest.fixture
def dfa_un_etat_sans_boucle():
    """Un seul état, final, sans transition : langage {epsilon}."""
    return ExtendedDFA(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {}},
        initial_state="q0",
        final_states={"q0"},
        allow_partial=True,
    )


@pytest.fixture
def nfa_epsilon():
    """Langage a+ b. L'état q2 n'est atteignable que par epsilon et ne
    mène nulle part (accessible mais non coaccessible)."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q0", "q1"}, "": {"q2"}},
            "q1": {"b": {"q3"}},
            "q2": {},
            "q3": {},
        },
        initial_state="q0",
        final_states={"q3"},
    )


@pytest.fixture
def nfa_cycle_epsilon():
    """Cycle de transitions epsilon uniquement : langage {epsilon}."""
    return ExtendedNFA(
        states={"p", "q"},
        input_symbols={"a"},
        transitions={"p": {"": {"q"}}, "q": {"": {"p"}}},
        initial_state="p",
        final_states={"p"},
    )

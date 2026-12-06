"""Automates d'exemple réutilisables (tests, notebooks, vidéo de démonstration)."""

from itertools import product as cartesian

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def all_words(alphabet, max_length):
    """Tous les mots sur ``alphabet`` de longueur 0 à ``max_length``."""
    for length in range(max_length + 1):
        for letters in cartesian(sorted(alphabet), repeat=length):
            yield "".join(letters)


def dfa_even_a():
    """Mots sur {a, b} avec un nombre pair de a (complet, 2 états)."""
    return ExtendedDFA(
        states={"e", "o"},
        input_symbols={"a", "b"},
        transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "o"}},
        initial_state="e",
        final_states={"e"},
    )


def dfa_even_a_renamed():
    """Même automate que ``dfa_even_a`` avec des états renommés."""
    return ExtendedDFA(
        states={"x", "y"},
        input_symbols={"a", "b"},
        transitions={"x": {"a": "y", "b": "x"}, "y": {"a": "x", "b": "y"}},
        initial_state="x",
        final_states={"x"},
    )


def dfa_even_a_redundant():
    """Même langage que ``dfa_even_a`` avec 4 états (non minimal)."""
    return ExtendedDFA(
        states={"s0", "s1", "s2", "s3"},
        input_symbols={"a", "b"},
        transitions={
            "s0": {"a": "s1", "b": "s0"},
            "s1": {"a": "s2", "b": "s1"},
            "s2": {"a": "s3", "b": "s2"},
            "s3": {"a": "s0", "b": "s3"},
        },
        initial_state="s0",
        final_states={"s0", "s2"},
    )


def dfa_mult3_a():
    """Mots sur {a, b} dont le nombre de a est multiple de 3 (3 états)."""
    return ExtendedDFA(
        states={"0", "1", "2"},
        input_symbols={"a", "b"},
        transitions={
            "0": {"a": "1", "b": "0"},
            "1": {"a": "2", "b": "1"},
            "2": {"a": "0", "b": "2"},
        },
        initial_state="0",
        final_states={"0"},
    )


def dfa_partial():
    """Automate partiel du poly : q0 -a-> q1 -b-> q2, boucle a sur q2."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {"a": "q2"}},
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


def dfa_only_epsilon_word():
    """Langage {epsilon} sur {a, b} (partiel)."""
    return ExtendedDFA(
        states={"q0"},
        input_symbols={"a", "b"},
        transitions={"q0": {}},
        initial_state="q0",
        final_states={"q0"},
        allow_partial=True,
    )


def dfa_no_word():
    """Langage vide sur {a, b} (partiel)."""
    return ExtendedDFA(
        states={"q0"},
        input_symbols={"a", "b"},
        transitions={"q0": {}},
        initial_state="q0",
        final_states=set(),
        allow_partial=True,
    )


def nfa_ends_with_ab():
    """NFA (sans epsilon) : mots qui se terminent par ab."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q0", "q1"}, "b": {"q0"}},
            "q1": {"b": {"q2"}},
            "q2": {},
        },
        initial_state="q0",
        final_states={"q2"},
    )


def nfa_deterministic():
    """NFA sans epsilon ni choix : en fait déterministe (partiel)."""
    return ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q1"}}, "q1": {"b": {"q0"}}},
        initial_state="q0",
        final_states={"q1"},
    )


def nfa_with_epsilon():
    """NFA avec epsilon : q0 -eps-> q1 ; q0 -a-> q0 ; q1 -b-> q2 (final)."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"": {"q1"}, "a": {"q0"}},
            "q1": {"b": {"q2"}},
            "q2": {},
        },
        initial_state="q0",
        final_states={"q2"},
    )

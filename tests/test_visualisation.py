"""Tests du mixin de visualisation (DOT, SVG, TikZ, rendu Graphviz)."""

import xml.etree.ElementTree as ET

import pytest
from exemples import (
    dfa_even_a,
    dfa_only_epsilon_word,
    dfa_partial,
    nfa_ends_with_ab,
    nfa_with_epsilon,
)

from automata_extensions.fa import ExtendedDFA
from automata_extensions.fa.mixins.visualisation import find_dot

SVG = "{http://www.w3.org/2000/svg}"


def count_tag(root, tag):
    return len(list(root.iter(SVG + tag)))


# ----------------------------------------------------------------------
# DOT
# ----------------------------------------------------------------------
def test_dot_structure():
    dot = dfa_partial().to_dot()
    assert dot.startswith("digraph automate {")
    assert dot.rstrip().endswith("}")
    assert dot.count("doublecircle") == 1  # un seul état final
    assert dot.count("start ->") == 1
    assert dot.count(" -> ") == 4  # 3 transitions + la flèche initiale
    assert 'label="a"' in dot and 'label="b"' in dot


def test_dot_merges_parallel_edges_and_shows_epsilon():
    nfa = nfa_with_epsilon()
    dot = nfa.to_dot()
    assert 'label="ε"' in dot
    parallel = ExtendedDFA(
        states={"p", "q"},
        input_symbols={"a", "b"},
        transitions={"p": {"a": "q", "b": "q"}, "q": {"a": "q", "b": "q"}},
        initial_state="p",
        final_states={"q"},
    ).to_dot()
    assert 'label="a,b"' in parallel
    assert parallel.count(" -> ") == 3  # p->q, q->q, flèche initiale


def test_dot_escapes_quotes():
    dfa = ExtendedDFA(
        states={'q"1', "q2"},
        input_symbols={"a"},
        transitions={'q"1': {"a": "q2"}, "q2": {"a": "q2"}},
        initial_state='q"1',
        final_states={"q2"},
    )
    assert 'q\\"1' in dfa.to_dot()


def test_dot_formats_set_states():
    dfa = nfa_ends_with_ab().determinize()
    assert "{q0,q1}" in dfa.to_dot()


# ----------------------------------------------------------------------
# SVG
# ----------------------------------------------------------------------
def test_svg_is_well_formed_xml():
    root = ET.fromstring(dfa_partial().to_svg())
    assert root.tag == SVG + "svg"


def test_svg_draws_states_and_final_states():
    automaton = dfa_partial()  # 3 états dont 1 final
    root = ET.fromstring(automaton.to_svg())
    assert count_tag(root, "circle") == 3 + 1  # un cercle intérieur par état final
    labels = {t.text for t in root.iter(SVG + "text")}
    assert {"q0", "q1", "q2", "a", "b"} <= labels


def test_svg_loop_and_bidirectional_edges():
    root = ET.fromstring(dfa_even_a().to_svg())  # e <-> o et deux boucles
    paths = [p for p in root.iter(SVG + "path") if p.get("marker-end")]
    assert len(paths) == 1 + 4  # flèche initiale + 4 groupes d'arêtes


def test_svg_escapes_special_characters():
    dfa = ExtendedDFA(
        states={"<a&b>", "z"},
        input_symbols={"x"},
        transitions={"<a&b>": {"x": "z"}, "z": {"x": "z"}},
        initial_state="<a&b>",
        final_states={"z"},
    )
    root = ET.fromstring(dfa.to_svg())  # lève une erreur si le XML est invalide
    assert "<a&b>" in {t.text for t in root.iter(SVG + "text")}


def test_svg_single_state_without_transition():
    root = ET.fromstring(dfa_only_epsilon_word().to_svg())
    assert count_tag(root, "circle") == 2


def test_svg_handles_unreachable_states():
    dfa = ExtendedDFA(
        states={"a", "b", "z"},
        input_symbols={"x"},
        transitions={"a": {"x": "b"}, "b": {"x": "b"}, "z": {"x": "z"}},
        initial_state="a",
        final_states={"b"},
    )
    root = ET.fromstring(dfa.to_svg())
    assert count_tag(root, "circle") == 3 + 1


def test_repr_svg_for_notebooks():
    dfa = dfa_even_a()
    assert dfa._repr_svg_() == dfa.to_svg()


# ----------------------------------------------------------------------
# TikZ
# ----------------------------------------------------------------------
def test_tikz_structure():
    tikz = dfa_partial().to_tikz()
    assert tikz.startswith("\\begin{tikzpicture}")
    assert tikz.rstrip().endswith("\\end{tikzpicture}")
    assert tikz.count("\\node[") == 3
    assert tikz.count("accepting") == 1
    assert tikz.count("initial") == 1
    assert tikz.count("edge") == 3
    assert "[loop above]" in tikz  # boucle a sur q2


def test_tikz_bends_opposite_edges():
    assert dfa_even_a().to_tikz().count("bend left") == 2


def test_tikz_standalone_document():
    tikz = dfa_partial().to_tikz(standalone=True)
    assert tikz.startswith("\\documentclass")
    assert "\\usetikzlibrary{automata,positioning}" in tikz
    assert tikz.rstrip().endswith("\\end{document}")


def test_tikz_escapes_latex_and_epsilon():
    dfa = ExtendedDFA(
        states={"q_1", "q_2"},
        input_symbols={"a"},
        transitions={"q_1": {"a": "q_2"}, "q_2": {"a": "q_2"}},
        initial_state="q_1",
        final_states={"q_2"},
    )
    assert "q\\_1" in dfa.to_tikz()
    assert "\\varepsilon" in nfa_with_epsilon().to_tikz()


def test_tikz_without_transition():
    tikz = dfa_only_epsilon_word().to_tikz()
    assert "\\path" not in tikz
    assert tikz.count("\\node[") == 1


# ----------------------------------------------------------------------
# Sauvegarde et rendu
# ----------------------------------------------------------------------
def test_save_svg_dot_and_tex(tmp_path):
    dfa = dfa_even_a()
    svg = dfa.save(tmp_path / "a.svg")
    dot = dfa.save(tmp_path / "a.dot")
    tex = dfa.save(tmp_path / "a.tex")
    assert svg.read_text(encoding="utf-8").startswith("<svg")
    assert dot.read_text(encoding="utf-8").startswith("digraph")
    assert tex.read_text(encoding="utf-8").startswith("\\documentclass")


def test_save_unknown_extension(tmp_path):
    with pytest.raises(ValueError):
        dfa_even_a().save(tmp_path / "a.xyz")


def test_render_without_graphviz_gives_clear_error(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "automata_extensions.fa.mixins.visualisation.find_dot", lambda: None
    )
    with pytest.raises(RuntimeError, match="Graphviz"):
        dfa_even_a().render(tmp_path / "a.png")


@pytest.mark.skipif(find_dot() is None, reason="Graphviz (dot) non installé")
def test_render_with_graphviz(tmp_path):
    svg = dfa_even_a().render(tmp_path / "a.svg")
    png = dfa_even_a().render(tmp_path / "a.png")
    assert "<svg" in svg.read_text(encoding="utf-8")
    assert png.read_bytes().startswith(b"\x89PNG")

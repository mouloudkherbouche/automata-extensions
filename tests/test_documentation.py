"""Chaque exemple de la documentation PDF doit s'exécuter sans erreur et
chaque méthode publique doit avoir un exemple."""

import inspect
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "docs"))

import exemples_doc  # noqa: E402
from automata_extensions.fa import ExtendedDFA  # noqa: E402
from automata_extensions.fa.base import ExtendedFA  # noqa: E402

CAS = [(e[1], exemples_doc.code_complet(e[2], e[3])) for e in exemples_doc.EXEMPLES]


@pytest.mark.parametrize("nom, code", CAS, ids=[c[0] for c in CAS])
def test_exemple_s_execute(nom, code):
    exemples_doc.executer(code)


def test_toutes_les_methodes_publiques_ont_un_exemple():
    documentes = {e[1].split(".")[-1] for e in exemples_doc.EXEMPLES}
    manquantes = []
    for mixin in ExtendedFA.__mro__:
        if not mixin.__name__.endswith("Mixin"):
            continue
        for nom, valeur in vars(mixin).items():
            if not nom.startswith("_") and callable(valeur) and nom not in documentes:
                manquantes.append(f"{mixin.__name__}.{nom}")
    assert not manquantes, f"Méthodes sans exemple : {manquantes}"

"""Garde-fou : aucune méthode de l'extension ne doit masquer automata-lib.

Si une méthode d'un mixin porte le même nom qu'une méthode de DFA, NFA,
GNFA ou FA, elle prend la place de celle de la bibliothèque (les mixins
passent avant dans l'ordre de résolution) et peut casser ses algorithmes
internes. Ce test échoue dans ce cas et liste les noms en conflit.
"""

import pytest

from automata.fa.dfa import DFA
from automata.fa.fa import FA
from automata.fa.gnfa import GNFA
from automata.fa.nfa import NFA
from automata_extensions.fa import ExtendedDFA, ExtendedFA, ExtendedGNFA, ExtendedNFA
from automata_extensions.fa.mixins.analyse import AnalyseMixin
from automata_extensions.fa.mixins.conversions import ConversionMixin
from automata_extensions.fa.mixins.expressions import ExpressionMixin
from automata_extensions.fa.mixins.langages import LanguageMixin
from automata_extensions.fa.mixins.minimisation import MinimisationMixin
from automata_extensions.fa.mixins.operations import OperationsMixin
from automata_extensions.fa.mixins.relations import RelationsMixin
from automata_extensions.fa.mixins.simulation import SimulationMixin
from automata_extensions.fa.mixins.structure import StructureMixin
from automata_extensions.fa.mixins.visualisation import VisualisationMixin

# Attribut interne créé automatiquement par ABC : présent partout, sans danger.
IGNORED = {"_abc_impl"}


def own_names(cls):
    """Noms définis par ``cls`` elle-même (hors méthodes spéciales)."""
    return {
        name
        for name in vars(cls)
        if not (name.startswith("__") and name.endswith("__"))
    } - IGNORED


def library_names(*classes):
    names = set()
    for cls in classes:
        names |= set(dir(cls))
    return names


CASES = [
    (AnalyseMixin, (DFA, NFA, GNFA, FA)),
    (SimulationMixin, (DFA, NFA, GNFA, FA)),
    (OperationsMixin, (DFA, NFA, GNFA, FA)),
    (RelationsMixin, (DFA, NFA, GNFA, FA)),
    (ConversionMixin, (DFA, NFA, GNFA, FA)),
    (MinimisationMixin, (DFA, NFA, GNFA, FA)),
    (LanguageMixin, (DFA, NFA, GNFA, FA)),
    (ExpressionMixin, (DFA, NFA, GNFA, FA)),
    (StructureMixin, (DFA, NFA, GNFA, FA)),
    (VisualisationMixin, (DFA, NFA, GNFA, FA)),
    (ExtendedFA, (DFA, NFA, GNFA, FA)),
    (ExtendedDFA, (DFA, FA)),
    (ExtendedNFA, (NFA, FA)),
    (ExtendedGNFA, (GNFA, FA)),
]


@pytest.mark.parametrize("cls, library", CASES, ids=[c[0].__name__ for c in CASES])
def test_no_name_shadows_automata_lib(cls, library):
    clashes = own_names(cls) & library_names(*library)
    assert not clashes, f"{cls.__name__} masque automata-lib : {sorted(clashes)}"

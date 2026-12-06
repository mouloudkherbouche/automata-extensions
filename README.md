# automata-extensions

Extension pédagogique de la bibliothèque Python
[automata-lib](https://github.com/caleb531/automata) (version **9.2.0**),
réalisée dans le cadre du projet INF 352 (L2 Informatique, UGA).

> README provisoire : la version complète (fonctionnalités, exemples,
> licence, attribution) sera rédigée à la fin du projet.

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python -m pytest
```

## Exemple

```python
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"q0", "q1", "q2"},
    input_symbols={"a", "b"},
    transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {"a": "q2"}},
    initial_state="q0",
    final_states={"q2"},
    allow_partial=True,
)
print(dfa.accessible_states())
```

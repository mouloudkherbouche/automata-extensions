"""Génère la documentation exhaustive (HTML puis PDF) du projet.

Pour chaque classe et chaque méthode de ``exemples_doc.EXEMPLES`` : signature,
docstring (avec complexité), exemple minimal copiable-collable et **sortie
réelle** obtenue en exécutant l'exemple.

Utilisation (depuis la racine du projet, environnement virtuel activé) ::

    python docs/generer_documentation.py

Produit ``docs/documentation.html``. Le PDF s'obtient en ouvrant ce fichier
dans un navigateur puis *Imprimer → Enregistrer au format PDF*, ou
automatiquement si ``wkhtmltopdf`` est installé (option ``--pdf``).
"""

from __future__ import annotations

import html
import inspect
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER))
sys.path.insert(0, str(DOSSIER.parent))

import exemples_doc  # noqa: E402
from automata_extensions import regex as module_regex  # noqa: E402
from automata_extensions.fa import ExtendedDFA, ExtendedNFA  # noqa: E402
from automata_extensions.grammar import RegularGrammar, Tree  # noqa: E402
from automata_extensions.monoid import SyntacticMonoid  # noqa: E402
from automata_extensions.morphism import Morphism  # noqa: E402

CLASSES = {
    "ExtendedDFA": ExtendedDFA,
    "ExtendedNFA": ExtendedNFA,
    "Regex": module_regex.Regex,
    "RegularGrammar": RegularGrammar,
    "Tree": Tree,
    "Morphism": Morphism,
    "SyntacticMonoid": SyntacticMonoid,
}

CSS = """
@page { size: A4; margin: 18mm; }
body { font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 10.5pt; color: #1b1b1b; line-height: 1.4; }
h1 { font-size: 22pt; border-bottom: 2px solid #1f4e79; padding-bottom: 4px; color: #1f4e79; }
h2 { font-size: 16pt; color: #1f4e79; margin-top: 26px; page-break-before: always; }
h3 { font-size: 12pt; margin: 18px 0 4px 0; font-family: 'DejaVu Sans Mono', monospace; }
.cover { text-align: center; margin-top: 150px; page-break-after: always; }
.cover h1 { border: none; font-size: 30pt; }
.cover p { font-size: 13pt; margin: 6px; }
.entree { page-break-inside: avoid; margin-bottom: 14px; }
pre { background: #f4f6f8; border: 1px solid #d5dbe1; border-radius: 4px; padding: 7px 9px;
      font-family: 'DejaVu Sans Mono', monospace; font-size: 8.6pt; white-space: pre-wrap; margin: 4px 0; }
pre.doc { background: #fff; border: none; border-left: 3px solid #1f4e79; font-size: 8.6pt; }
pre.sortie { background: #eef6ee; border-color: #c4dcc4; }
.etiquette { font-size: 8pt; text-transform: uppercase; color: #666; margin-top: 6px; letter-spacing: .05em; }
code { font-family: 'DejaVu Sans Mono', monospace; }
ul.toc { columns: 2; font-size: 10pt; }
table { border-collapse: collapse; } td, th { border: 1px solid #ccc; padding: 3px 8px; }
"""


def resoudre(nom: str):
    """Retourne l'objet Python (méthode, fonction, classe) désigné par ``nom``."""
    if "." in nom:
        classe, membre = nom.split(".", 1)
        objet = getattr(CLASSES[classe], membre)
    elif nom in CLASSES:
        objet = CLASSES[nom]
    elif hasattr(ExtendedDFA, nom):
        objet = getattr(ExtendedDFA, nom)
    else:
        objet = getattr(module_regex, nom)
    return objet.fget if isinstance(objet, property) else objet


def signature(nom: str, objet) -> str:
    """Signature lisible (sans ``self``)."""
    court = nom.split(".")[-1]
    try:
        texte = str(inspect.signature(objet))
    except (TypeError, ValueError):
        return court
    texte = texte.replace("(self, ", "(").replace("(self)", "()").replace("(cls, ", "(").replace("(cls)", "()")
    texte = texte.replace("'", "")
    return f"{court}{texte}"


def docstring(objet) -> str:
    texte = inspect.getdoc(objet) or "(pas de description)"
    if inspect.isclass(objet):  # le constructeur est décrit dans la docstring de la classe
        return texte
    return texte


def construire_html() -> str:
    sections: dict[str, list] = {}
    for section, nom, preambules, corps in exemples_doc.EXEMPLES:
        sections.setdefault(section, []).append((nom, preambules, corps))

    parties = [
        f"<html><head><meta charset='utf-8'><title>Documentation automata-extensions</title><style>{CSS}</style></head><body>",
        "<div class='cover'><h1>automata-extensions</h1>"
        "<p>Documentation exhaustive</p><p>Extension pédagogique de automata-lib 9.2.0</p><br>"
        "<p><b>Mouloud Kherbouche</b></p><p>L2 Informatique, Université Grenoble Alpes</p><p>INF 352</p>"
        f"<p>{date.today().strftime('%d/%m/%Y')}</p></div>",
        "<h1>Introduction</h1>",
        "<p><code>automata-extensions</code> enrichit <code>DFA</code>, <code>NFA</code> et <code>GNFA</code> de "
        "<code>automata-lib</code> (version 9.2.0, jamais modifiée) par héritage et mixins. "
        "Les automates étendus se construisent exactement comme ceux de la bibliothèque.</p>",
        "<h3>Conventions</h3><ul>"
        "<li><b>Immuabilité</b> : aucune méthode ne modifie l'automate ; elle retourne un nouvel objet.</li>"
        "<li><b>Composition</b> : <code>dfa.trim().minimize()</code>, <code>nfa.determinize().minimize()</code>…</li>"
        "<li><b>Noms</b> : aucun nom ne masque automata-lib (<code>complemented</code>, <code>language_union</code>…).</li>"
        "<li><b>ε</b> est noté <code>''</code> dans les transitions d'un NFA.</li>"
        "<li><b>Mots</b> : chaînes de caractères (un caractère par symbole).</li>"
        "<li><b>Complexité</b> : indiquée dans chaque docstring (n = nombre d'états, |Σ| = taille de l'alphabet).</li></ul>",
        "<h3>Installation</h3><pre>python -m venv .venv\n.venv\\Scripts\\activate      (Windows)\n"
        "pip install -r requirements.txt\npip install -e .</pre>",
        "<p>Chaque exemple ci-dessous est <b>complet</b> : il peut être copié dans un fichier "
        "<code>.py</code> et exécuté tel quel. La sortie affichée est celle de l'exécution réelle.</p>",
        "<h3>Sommaire</h3><ul class='toc'>",
    ]
    for section, entrees in sections.items():
        parties.append(f"<li>{html.escape(section)} ({len(entrees)})</li>")
    parties.append("</ul>")

    total = 0
    for section, entrees in sections.items():
        parties.append(f"<h2>{html.escape(section)}</h2>")
        for nom, preambules, corps in entrees:
            objet = resoudre(nom)
            code = exemples_doc.code_complet(preambules, corps)
            sortie = exemples_doc.executer(code).rstrip("\n") or "(aucun affichage)"
            parties.append(
                "<div class='entree'>"
                f"<h3>{html.escape(signature(nom, objet) if not inspect.isclass(objet) else nom)}</h3>"
                f"<pre class='doc'>{html.escape(docstring(objet))}</pre>"
                "<div class='etiquette'>Exemple</div>"
                f"<pre>{html.escape(code.rstrip())}</pre>"
                "<div class='etiquette'>Sortie</div>"
                f"<pre class='sortie'>{html.escape(sortie)}</pre></div>"
            )
            total += 1
    parties.append(f"<p><i>{total} entrées documentées.</i></p></body></html>")
    return "\n".join(parties)


def main() -> None:
    sortie = DOSSIER / "documentation.html"
    sortie.write_text(construire_html(), encoding="utf-8")
    print(f"HTML écrit : {sortie}")
    if "--pdf" in sys.argv:
        outil = shutil.which("wkhtmltopdf")
        if outil is None:
            sys.exit("wkhtmltopdf introuvable : ouvrir le HTML et imprimer en PDF.")
        pdf = DOSSIER / "documentation.pdf"
        subprocess.run([outil, "--enable-local-file-access", "--page-size", "A4", "--outline", str(sortie), str(pdf)], check=True)
        print(f"PDF écrit : {pdf}")


if __name__ == "__main__":
    main()

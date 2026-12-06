"""Mixin de visualisation : DOT, SVG, TikZ et rendu Graphviz.

``to_dot``, ``to_svg`` et ``to_tikz`` sont écrits en Python pur : ils ne
dépendent pas du programme Graphviz. Seul ``render`` (PDF, PNG, ou SVG de
meilleure qualité) appelle la commande ``dot`` si elle est installée.

Dans un notebook Jupyter, un automate s'affiche directement (méthode
``_repr_svg_``).
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

EPSILON = "ε"

_GRAPHVIZ_WINDOWS_PATHS = (
    r"C:\Program Files\Graphviz\bin\dot.exe",
    r"C:\Program Files (x86)\Graphviz\bin\dot.exe",
)


def format_state(state) -> str:
    """Texte lisible d'un état (ensembles et couples inclus)."""
    if isinstance(state, (set, frozenset)):
        if not state:
            return "∅"
        return "{" + ",".join(sorted(format_state(s) for s in state)) + "}"
    if isinstance(state, tuple):
        return "(" + ",".join(format_state(s) for s in state) + ")"
    return str(state)


def format_labels(symbols) -> str:
    """Réunit les étiquettes de transitions parallèles : ``a,b`` ; ε pour ''."""
    return ",".join(sorted(EPSILON if s == "" else str(s) for s in set(symbols)))


def latex_escape(text: str) -> str:
    """Échappe les caractères spéciaux de LaTeX."""
    replacements = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "_": r"\_",
        "#": r"\#",
        "%": r"\%",
        "&": r"\&",
        "$": r"\$",
        "^": r"\^{}",
        "~": r"\~{}",
    }
    return "".join(replacements.get(c, c) for c in text)


def dot_escape(text: str) -> str:
    """Échappe un texte placé entre guillemets dans un fichier DOT."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def find_dot() -> Optional[str]:
    """Chemin de la commande Graphviz ``dot``, ou ``None`` si introuvable."""
    found = shutil.which("dot")
    if found:
        return found
    for path in _GRAPHVIZ_WINDOWS_PATHS:
        if os.path.exists(path):
            return path
    return None


class VisualisationMixin:
    """Export graphique d'un automate fini."""

    # ------------------------------------------------------------------
    # Données communes
    # ------------------------------------------------------------------
    def _grouped_edges(self) -> Dict[Tuple, str]:
        """Arêtes regroupées : ``(source, cible) -> "a,b"`` (étiquettes triées)."""
        symbols: Dict[Tuple, list] = {}
        for src, symbol, dst in self._edges():
            symbols.setdefault((src, dst), []).append(symbol)
        return {pair: format_labels(s) for pair, s in symbols.items()}

    def _layers(self) -> Tuple[List[list], Dict]:
        """Répartit les états en couches (distance depuis l'état initial).

        Les états inaccessibles forment une dernière couche. Retourne
        ``(couches, couche de chaque état)``.
        """
        graph = self._adjacency()
        start = self._start()
        depth = {start: 0}
        found = [start]
        queue = deque([start])
        while queue:
            q = queue.popleft()
            for p in graph[q]:
                if p not in depth:
                    depth[p] = depth[q] + 1
                    found.append(p)
                    queue.append(p)
        layers: List[list] = [[] for _ in range(max(depth.values()) + 1)]
        for q in found:
            layers[depth[q]].append(q)
        rest = sorted((q for q in self.states if q not in depth), key=repr)
        if rest:
            layers.append(rest)
            for q in rest:
                depth[q] = len(layers) - 1
        return layers, depth

    # ------------------------------------------------------------------
    # 40. Export DOT
    # ------------------------------------------------------------------
    def to_dot(self, rankdir: str = "LR") -> str:
        """Génère la description Graphviz (langage DOT) de l'automate.

        Les états finaux sont doublement cerclés ; une flèche entrante
        marque l'état initial ; les transitions parallèles sont fusionnées
        (``a,b``) et ε est affiché ``ε``.

        Paramètres
        ----------
        rankdir : orientation du graphe (``"LR"`` de gauche à droite, ``"TB"``
            de haut en bas).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        layers, _ = self._layers()
        order = [q for layer in layers for q in layer]
        ids = {q: f"n{i}" for i, q in enumerate(order)}
        finals = self._finals()
        lines = [
            "digraph automate {",
            f"  rankdir={rankdir};",
            '  node [shape=circle, fontname="Helvetica"];',
            '  edge [fontname="Helvetica"];',
            '  start [shape=point, label=""];',
        ]
        for q in order:
            shape = "doublecircle" if q in finals else "circle"
            label = dot_escape(format_state(q))
            lines.append(f'  {ids[q]} [label="{label}", shape={shape}];')
        lines.append(f"  start -> {ids[self._start()]};")
        for (src, dst), label in sorted(
            self._grouped_edges().items(), key=lambda item: (repr(item[0][0]), repr(item[0][1]))
        ):
            lines.append(f'  {ids[src]} -> {ids[dst]} [label="{dot_escape(label)}"];')
        lines.append("}")
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------------
    # 41. Export SVG (Python pur)
    # ------------------------------------------------------------------
    def to_svg(self) -> str:
        """Génère un dessin SVG autonome de l'automate (sans Graphviz).

        Placement en couches par distance depuis l'état initial. Pour un
        rendu de meilleure qualité, utiliser :meth:`render` avec Graphviz.

        Complexité
        ----------
        O(|Q| + |E|)
        """
        layers, depth = self._layers()
        labels = {q: format_state(q) for q in self.states}
        radius = max(20, min(48, 4 * max(len(t) for t in labels.values()) + 6))
        step_x = 2 * radius + 90
        step_y = 2 * radius + 50
        tallest = max(len(layer) for layer in layers)
        margin_left, margin_top = 90, 3 * radius + 10
        pos = {}
        for i, layer in enumerate(layers):
            shift = (tallest - len(layer)) / 2
            for j, q in enumerate(layer):
                pos[q] = (margin_left + i * step_x, margin_top + (j + shift) * step_y)
        # Étendue du dessin : mise à jour au fur et à mesure des éléments tracés
        xs: List[float] = []
        ys: List[float] = []
        for x, y in pos.values():
            xs += [x - radius, x + radius]
            ys += [y - radius, y + radius]
        start_x, start_y = pos[self._start()]
        xs.append(start_x - radius - 40)

        def unit(vx: float, vy: float) -> Tuple[float, float]:
            length = math.hypot(vx, vy) or 1.0
            return vx / length, vy / length

        grouped = self._grouped_edges()
        finals = self._finals()
        parts: List[str] = []
        # Flèche de l'état initial
        sx, sy = pos[self._start()]
        parts.append(
            f'<path d="M {sx - radius - 40:.1f} {sy:.1f} L {sx - radius:.1f} {sy:.1f}" '
            'stroke="#222" stroke-width="1.5" fill="none" marker-end="url(#arrow)"/>'
        )
        # Transitions
        for (src, dst), label in grouped.items():
            x0, y0 = pos[src]
            x1, y1 = pos[dst]
            text = xml_escape(label)
            if src == dst:
                path = (
                    f"M {x0 - 0.6 * radius:.1f} {y0 - 0.8 * radius:.1f} "
                    f"C {x0 - 1.6 * radius:.1f} {y0 - 2.6 * radius:.1f} "
                    f"{x0 + 1.6 * radius:.1f} {y0 - 2.6 * radius:.1f} "
                    f"{x0 + 0.6 * radius:.1f} {y0 - 0.8 * radius:.1f}"
                )
                lx, ly = x0, y0 - 2.15 * radius
                xs += [x0 - 1.3 * radius, x0 + 1.3 * radius]
                ys.append(y0 - 2.3 * radius)
            else:
                length = math.hypot(x1 - x0, y1 - y0)
                nx, ny = unit(-(y1 - y0), x1 - x0)
                skips = abs(depth[dst] - depth[src]) >= 2  # saute une couche
                bend = (dst, src) in grouped or depth[dst] <= depth[src] or skips
                offset = (0.3 * length + (3.5 * radius if skips else 0.0)) if bend else 0.0
                cx = (x0 + x1) / 2 + nx * offset
                cy = (y0 + y1) / 2 + ny * offset
                ux, uy = unit(cx - x0, cy - y0)
                vx, vy = unit(cx - x1, cy - y1)
                ax, ay = x0 + radius * ux, y0 + radius * uy
                bx, by = x1 + radius * vx, y1 + radius * vy
                path = f"M {ax:.1f} {ay:.1f} Q {cx:.1f} {cy:.1f} {bx:.1f} {by:.1f}"
                lx = 0.25 * ax + 0.5 * cx + 0.25 * bx + nx * 10
                ly = 0.25 * ay + 0.5 * cy + 0.25 * by + ny * 10 + 4
                xs += [ax, bx, 0.25 * ax + 0.5 * cx + 0.25 * bx]
                ys += [ay, by, 0.25 * ay + 0.5 * cy + 0.25 * by]
            xs += [lx - 8 * len(label), lx + 8 * len(label)]
            ys += [ly - 16, ly + 6]
            parts.append(
                f'<path d="{path}" stroke="#222" stroke-width="1.5" fill="none" '
                'marker-end="url(#arrow)"/>'
            )
            parts.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" '
                f'fill="#0b4f9c">{text}</text>'
            )
        # États
        for q, (x, y) in pos.items():
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="white" '
                'stroke="#222" stroke-width="1.5"/>'
            )
            if q in finals:
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius - 4}" fill="none" '
                    'stroke="#222" stroke-width="1.5"/>'
                )
            parts.append(
                f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle">'
                f"{xml_escape(labels[q])}</text>"
            )
        min_x, min_y = min(xs) - 20, min(ys) - 20
        width, height = max(xs) + 20 - min_x, max(ys) + 20 - min_y
        header = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" '
            f'height="{height:.0f}" viewBox="{min_x:.0f} {min_y:.0f} '
            f'{width:.0f} {height:.0f}" '
            'font-family="Helvetica, Arial, sans-serif" font-size="14">',
            "<defs>",
            '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
            'markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" '
            'orient="auto-start-reverse">'
            '<path d="M 0 0 L 10 5 L 0 10 z" fill="#222"/></marker>',
            "</defs>",
            f'<rect x="{min_x:.0f}" y="{min_y:.0f}" width="{width:.0f}" '
            f'height="{height:.0f}" fill="white"/>',
        ]
        return "\n".join(header + parts + ["</svg>"]) + "\n"

    def _repr_svg_(self) -> str:
        """Affichage automatique dans un notebook Jupyter."""
        return self.to_svg()

    # ------------------------------------------------------------------
    # 41. Export TikZ (Python pur)
    # ------------------------------------------------------------------
    def to_tikz(self, standalone: bool = False) -> str:
        """Génère le code TikZ (bibliothèque ``automata``) de l'automate.

        Paramètres
        ----------
        standalone : si vrai, produit un document LaTeX complet, compilable
            tel quel avec ``pdflatex`` ; sinon, seulement l'environnement
            ``tikzpicture`` (il faut alors charger
            ``\\usetikzlibrary{automata,positioning}``).

        Complexité
        ----------
        O(|Q| + |E|)
        """
        layers, depth = self._layers()
        names: Dict = {}
        coords: Dict = {}
        for i, layer in enumerate(layers):
            for j, q in enumerate(layer):
                names[q] = f"s{len(names)}"
                coords[q] = (3.0 * i, -2.5 * j)
        finals = self._finals()
        start = self._start()
        lines = [
            r"\begin{tikzpicture}[->,>=stealth',shorten >=1pt,auto,semithick,"
            r"every state/.style={minimum size=0.9cm}]"
        ]
        for q, name in names.items():
            options = ["state"]
            if q == start:
                options.append("initial")
            if q in finals:
                options.append("accepting")
            x, y = coords[q]
            label = latex_escape(format_state(q))
            lines.append(
                f"  \\node[{','.join(options)}] ({name}) at ({x:.1f},{y:.1f}) {{{label}}};"
            )
        grouped = self._grouped_edges()
        by_source: Dict = {}
        for (src, dst), label in grouped.items():
            by_source.setdefault(src, []).append((dst, label))
        if by_source:
            lines.append(r"  \path[->]")
            for src in names:
                if src not in by_source:
                    continue
                lines.append(f"    ({names[src]})")
                for dst, label in sorted(by_source[src], key=lambda e: repr(e[0])):
                    text = latex_escape(label).replace(EPSILON, r"$\varepsilon$")
                    if src == dst:
                        style = "[loop above]"
                    elif (dst, src) in grouped or depth[dst] <= depth[src]:
                        style = "[bend left]"
                    else:
                        style = ""
                    option = f" {style}" if style else ""
                    lines.append(f"      edge{option} node {{{text}}} ({names[dst]})")
            lines[-1] += ";"
        lines.append(r"\end{tikzpicture}")
        picture = "\n".join(lines)
        if not standalone:
            return picture + "\n"
        return (
            "\\documentclass[tikz,border=5pt]{standalone}\n"
            "\\usetikzlibrary{automata,positioning}\n"
            "\\begin{document}\n"
            f"{picture}\n"
            "\\end{document}\n"
        )

    # ------------------------------------------------------------------
    # Rendu et sauvegarde
    # ------------------------------------------------------------------
    def render(self, path, format: Optional[str] = None) -> Path:
        """Produit une image avec Graphviz (``svg``, ``png`` ou ``pdf``).

        Nécessite la commande ``dot`` (Windows : ``winget install
        Graphviz.Graphviz``, puis redémarrer le terminal).

        Paramètres
        ----------
        path : fichier de sortie.
        format : format Graphviz ; par défaut l'extension du fichier.

        Lève
        ----
        RuntimeError
            Si Graphviz est introuvable ou échoue.
        """
        target = Path(path)
        fmt = (format or target.suffix.lstrip(".")).lower()
        if not fmt:
            raise ValueError("Indiquez un format (extension .svg, .png ou .pdf).")
        executable = find_dot()
        if executable is None:
            raise RuntimeError(
                "Graphviz (commande 'dot') est introuvable. Installez-le "
                "(Windows : winget install Graphviz.Graphviz) puis rouvrez le "
                "terminal. to_svg() et to_tikz() fonctionnent sans Graphviz."
            )
        result = subprocess.run(
            [executable, f"-T{fmt}", "-o", str(target)],
            input=self.to_dot().encode("utf-8"),
            capture_output=True,
        )
        if result.returncode != 0:
            raise RuntimeError(
                "Graphviz a échoué : " + result.stderr.decode("utf-8", "replace")
            )
        return target

    def save(self, path) -> Path:
        """Enregistre l'automate selon l'extension du fichier.

        ``.svg`` (Python pur), ``.dot``, ``.tex`` ou ``.tikz`` (document
        LaTeX complet), ``.png`` et ``.pdf`` (via Graphviz).
        """
        target = Path(path)
        suffix = target.suffix.lower()
        if suffix == ".svg":
            target.write_text(self.to_svg(), encoding="utf-8")
        elif suffix in (".dot", ".gv"):
            target.write_text(self.to_dot(), encoding="utf-8")
        elif suffix in (".tex", ".tikz"):
            target.write_text(self.to_tikz(standalone=True), encoding="utf-8")
        elif suffix in (".png", ".pdf"):
            self.render(target)
        else:
            raise ValueError(f"Extension non supportée : {suffix!r}")
        return target

"""Chemical structures are an optional vector-content adapter, not a core concept."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns

from mpl_timeline import Layout, Node, Theme, timelineplot
from mpl_timeline.adapters.rdkit import MoleculeContent


ROOT = Path(__file__).resolve().parents[1]

plt.rcParams["font.family"] = "Arial"
plt.rcParams.update({'pdf.fonttype': 42, 'svg.fonttype': 'none'})
plt.rcParams["ps.fonttype"] = 42
sns.set_context("paper")


TRACERS = [
    ("¹¹C-Pittsburgh compound B", 2004.0, "[11CH3]NC1=CC=C(C=C1)C2=NC3=C(S2)C=C(C=C3)O", "top"),
    ("¹⁸F-Florbetapir", 2012.0, "CNC1=CC=C(C=C1)/C=C/C2=CN=C(C=C2)O[*]", "bottom"),
    ("¹⁸F-Flutemetamol", 2013.0, "CNC1=C(C=C(C=C1)C2=NC3=C(S2)C=C(C=C3)O)[18F]", "top"),
    ("¹⁸F-NAV4694", 2013.25, "CNC1=NC(=C(C=C1)C2=CC3=C(O2)C=CC(=C3)O)[18F]", "bottom"),
    ("¹⁸F-Florbetaben", 2014.0, "CNC1=CC=C(C=C1)/C=C/C2=CC=C(C=C2)O[*]", "top"),
    ("¹⁸F-Florapronol", 2018.0, "CNC1=NC(=CC=C1)C2=NC3=C(S2)C=C(C=C3)OC[C@@H](C[18F])O", "bottom"),
    ("¹⁸F-Florbetazine", 2023.5, "[*]OC1=CC=C(/C=N/N=C/C2=CC=C(NC)C=C2)C=C1", "top"),
]


def build_figure():
    nodes = []
    for index, (title, year, smiles, side) in enumerate(TRACERS):
        nodes.append(
            Node(
                id=f"tracer-{index}",
                x=year,
                title=title,
                content=MoleculeContent(smiles, width=88),
                side=side,
                lean="right",
                width=94,
            )
        )
    theme = Theme(title_size=6.8, marker_size=5.5)
    layout = Layout(
        minimum_level=30,
        leader_angle=82,
        horizontal_length=10,
        horizontal_direction="right",
        card_padding=(2, 2),
        title_gap=2,
        collision_padding=3,
    )
    fig, ax = plt.subplots(figsize=(7.2, 5.4))
    fig.subplots_adjust(left=0.03, right=0.985, top=0.98, bottom=0.10)
    result = timelineplot(
        nodes=nodes,
        layout=layout,
        theme=theme,
        ax=ax,
        xlim=(2002.8, 2030.0),
        xticks=(2004, 2008, 2012, 2016, 2020, 2024, 2028),
        baseline_extent=(2003.15, 2029.3),
        legend=False,
    )
    ax.set_title(
        "Amyloid PET Tracer Development Timeline",
        fontsize=9.5,
        fontweight="bold",
        color=theme.ink,
        loc="left",
        y=0.975,
        pad=0,
    )
    ax.tick_params(axis="x", direction="out", length=5, width=0.8, labelsize=8)
    ax.grid(False)
    sns.despine(ax=ax, left=True, right=True, top=True, bottom=False)
    return fig, result


if __name__ == "__main__":
    figure, _ = build_figure()
    output = ROOT / "output"
    output.mkdir(parents=True, exist_ok=True)
    figure.savefig(output / "tracer_chemistry_v2.svg")
    figure.savefig(output / "tracer_chemistry_v2.pdf")
    figure.savefig(output / "tracer_chemistry_v2.png", dpi=300)
    figure.savefig(output / "tracer_chemistry_v2.tiff", dpi=600, pil_kwargs={"compression": "tiff_lzw"})
    preview = ROOT / "docs" / "images"
    preview.mkdir(parents=True, exist_ok=True)
    figure.savefig(preview / "tracer_chemistry.png", dpi=300)
    plt.close(figure)

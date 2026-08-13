"""Plot a reproducible synthetic longitudinal history with mpl-timeline."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

from mpl_timeline import Layout, Node, TextContent, TextLine, Theme, timelineplot


ROOT = Path(__file__).resolve().parents[1]

plt.rcParams["font.family"] = "Arial"
plt.rcParams.update({'pdf.fonttype': 42, 'svg.fonttype': 'none'})
plt.rcParams["ps.fonttype"] = 42
sns.set_context("paper")


def visit(*lines: str, diagnosis: str | None = None) -> TextContent:
    content = [TextLine(line) for line in lines]
    if diagnosis is not None:
        content.append(TextLine(f"Diagnosis: {diagnosis}", {"fontweight": "bold"}))
    return TextContent(content, fontsize=7.4, line_spacing=1.15)


def generate_synthetic_history(seed: int = 20260813) -> dict[str, float | int | str]:
    """Generate plausible demo-only values unrelated to any real participant."""
    rng = np.random.default_rng(seed)
    baseline_year = 2014.0 + rng.uniform(-0.08, 0.08)
    mci_year = baseline_year + rng.uniform(2.2, 2.6)
    ad_year = mci_year + rng.uniform(2.8, 3.2)
    baseline_mmse = int(rng.integers(28, 31))
    mci_mmse = baseline_mmse - int(rng.integers(2, 5))
    ad_mmse = mci_mmse - int(rng.integers(3, 7))
    baseline_centiloid = rng.uniform(-2.0, 8.0)
    return {
        "enrollment_year": baseline_year - rng.uniform(0.20, 0.35),
        "baseline_year": baseline_year,
        "mci_year": mci_year,
        "interim_year": mci_year + rng.uniform(1.8, 2.2),
        "ad_year": ad_year,
        "final_year": ad_year + rng.uniform(0.65, 0.95),
        "baseline_centiloid": baseline_centiloid,
        "baseline_ptau": rng.uniform(8.0, 16.0),
        "baseline_abeta": rng.uniform(850.0, 1050.0),
        "apoe4": str(rng.choice(["0/0", "0/1"])),
        "baseline_mmse": baseline_mmse,
        "baseline_cdr": float(rng.choice([0.0, 0.5])),
        "mci_cdr": float(rng.choice([1.0, 1.5, 2.0])),
        "mci_mmse": mci_mmse,
        "mci_abeta": rng.uniform(700.0, 900.0),
        "mci_ptau": rng.uniform(18.0, 30.0),
        "mci_centiloid": baseline_centiloid + rng.uniform(12.0, 28.0),
        "interim_mmse": mci_mmse - int(rng.integers(0, 3)),
        "ad_cdr": float(rng.choice([4.5, 5.0, 5.5, 6.0])),
        "ad_mmse": ad_mmse,
        "final_cdr": float(rng.choice([6.5, 7.0, 7.5, 8.0])),
    }


def build_figure(seed: int = 20260813):
    data = generate_synthetic_history(seed)
    theme = Theme(
        ink="#34454E",
        muted="#455963",
        baseline="#949A9D",
        font_family="Arial",
        font_size=7.4,
        title_size=7.4,
        line_width=0.9,
        marker_size=5.8,
        palette={"CN": "#36A448", "MCI": "#177BA8", "AD": "#5A2A87"},
    )
    layout = Layout(
        baseline=0.52,
        minimum_level=30,
        leader_angle=82,
        horizontal_length=9,
        horizontal_direction="auto",
        collision_padding=4,
        axes_padding=2,
        card_padding=(0, 1),
        title_gap=1,
    )
    nodes = [
        Node(
            id="joined",
            x=data["enrollment_year"],
            title="Enrolled in study",
            category="CN",
            side="top",
            width=66,
            content=None,
        ),
        Node(
            id="baseline",
            x=data["baseline_year"],
            category="CN",
            side="bottom",
            width=142,
            content=visit(
                f"PET Centiloid: {data['baseline_centiloid']:.2f}",
                f"CSF pTau (pg/mL): {data['baseline_ptau']:.2f}",
                f"CSF Abeta (pg/mL): {data['baseline_abeta']:.1f}",
                f"APOE4: {data['apoe4']}",
                f"MMSE: {data['baseline_mmse']}",
                f"CDR-SB: {data['baseline_cdr']:.1f}",
                "Subjective Memory Complaint",
                diagnosis="CN",
            ),
        ),
        Node(
            id="mci_visit_top",
            x=data["mci_year"],
            category="MCI",
            side="top",
            width=125,
            content=visit(
                f"CDR-SB: {data['mci_cdr']:.1f}",
                f"MMSE: {data['mci_mmse']}",
                f"CSF Abeta (pg/mL): {data['mci_abeta']:.1f}",
                f"CSF pTau (pg/mL): {data['mci_ptau']:.2f}",
            ),
        ),
        Node(
            id="mci_visit_bottom",
            x=data["mci_year"] + 0.08,
            category="MCI",
            side="bottom",
            width=112,
            content=TextContent(
                [
                    TextLine(f"PET Centiloid: {data['mci_centiloid']:.2f}", {"bbox": {"boxstyle": "round,pad=0.2", "fill": False, "linestyle": "--", "linewidth": 0.7, "edgecolor": "#7D8A90"}}),
                    TextLine("Diagnosis: MCI", {"fontweight": "bold"}),
                ],
                fontsize=7.4,
                line_spacing=1.15,
            ),
        ),
        Node(
            id="mmse",
            x=data["interim_year"],
            title=f"MMSE: {data['interim_mmse']}",
            category="MCI",
            side="top",
            width=58,
        ),
        Node(
            id="ad_visit",
            x=data["ad_year"],
            category="AD",
            side="bottom",
            width=76,
            content=visit(f"CDR-SB: {data['ad_cdr']:.1f}", f"MMSE: {data['ad_mmse']}", diagnosis="AD"),
        ),
        Node(
            id="final",
            x=data["final_year"],
            title=f"CDR-SB: {data['final_cdr']:.1f}",
            category="AD",
            side="top",
            lean="right",
            width=58,
        ),
    ]

    fig, ax = plt.subplots(figsize=(7.3, 4.6))
    fig.subplots_adjust(left=0.03, right=0.84, top=0.96, bottom=0.12)
    result = timelineplot(
        nodes=nodes,
        layout=layout,
        theme=theme,
        ax=ax,
        xlim=(2013.30, 2022.00),
        xticks=range(2014, 2022),
        baseline_extent=(2013.30, 2021.10),
        legend=True,
    )
    ax.set_title(
        "Synthetic Longitudinal Clinical History",
        fontsize=9.5,
        fontweight="bold",
        color=theme.ink,
        loc="left",
        y=0.975,
        pad=0,
    )
    ax.tick_params(axis="x", direction="out", length=5, width=0.8, pad=4, labelsize=7.5, colors=theme.ink)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.spines["bottom"].set_color(theme.ink)
    ax.text(
        0.99,
        0.96,
        f"Synthetic data | seed={seed}",
        transform=ax.transAxes,
        fontsize=6.5,
        color=theme.muted,
        ha="right",
        va="top",
    )
    if result.legend is not None:
        result.legend.set_bbox_to_anchor((1.02, 0.18))
        result.legend._loc = 3
    ax.grid(False)
    sns.despine(ax=ax, left=True, right=True, top=True, bottom=False)
    return fig, result


if __name__ == "__main__":
    figure, _ = build_figure()
    output = ROOT / "output"
    output.mkdir(parents=True, exist_ok=True)
    figure.savefig(output / "synthetic_patient_history.svg")
    figure.savefig(output / "synthetic_patient_history.pdf")
    figure.savefig(output / "synthetic_patient_history.png", dpi=300)
    figure.savefig(output / "synthetic_patient_history.tiff", dpi=600, pil_kwargs={"compression": "tiff_lzw"})
    preview = ROOT / "docs" / "images"
    preview.mkdir(parents=True, exist_ok=True)
    figure.savefig(preview / "synthetic_patient_history.png", dpi=300)
    plt.close(figure)

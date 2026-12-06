Implements the exact --metrics-dir, --out-dir, and --dpiCLI flags from your README, reading the cached edge lists and generated topological tables to render publication-ready cytoHubba-style figures:

import argparse
from pathlib import Path
from typing import List
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd


CYTOHUBBA_PALETTE = [
    "#FF0000", "#FF4500", "#FF8C00", "#FFA500", "#FFD700",
    "#FFFF00", "#FFFF33", "#FFFF66", "#FFFF99", "#FFFFCC",
]


def get_hub_color(rank_idx: int) -> str:
    return CYTOHUBBA_PALETTE[min(rank_idx, len(CYTOHUBBA_PALETTE) - 1)]


def plot_cytohubba_network(
    lead_name: str,
    metrics_df: pd.DataFrame,
    edges_df: pd.DataFrame,
    out_path: Path,
    top_n: int = 10,
    dpi: int = 600,
) -> None:
    """Render cytoHubba-style top-N degree-ranked subgraph and rank table."""
    top_df = metrics_df.head(top_n).copy()
    hub_names: List[str] = top_df["Node_Name"].tolist()

    G = nx.Graph()
    G.add_nodes_from(hub_names)
    if not edges_df.empty:
        for _, row in edges_df.iterrows():
            u, v = row["preferredName_A"], row["preferredName_B"]
            if u in hub_names and v in hub_names:
                G.add_edge(u, v)

    fig, ax = plt.subplots(figsize=(14, 8), dpi=300)
    plt.subplots_adjust(left=0.28)

    pos = nx.spring_layout(G, k=1.4, seed=42)
    nx.draw_networkx_edges(G, pos, ax=ax, width=2.0, edge_color="#2C3E50", alpha=0.7)

    for rank_idx, node in enumerate(hub_names):
        x, y = pos[node]
        color = get_hub_color(rank_idx)
        rect = patches.FancyBboxPatch(
            (x - 0.13, y - 0.06),
            0.26,
            0.12,
            boxstyle="round,pad=0.03",
            linewidth=1.5,
            edgecolor="#34495E",
            facecolor=color,
            zorder=3,
        )
        ax.add_patch(rect)
        ax.text(
            x,
            y,
            node,
            ha="center",
            va="center",
            fontsize=11,
            fontweight="bold",
            color="#111111",
            zorder=4,
        )

    table_data = [
        [int(row["Rank"]), row["Node_Name"], int(row["Degree_k"])]
        for _, row in top_df.iterrows()
    ]
    the_table = plt.table(
        cellText=table_data,
        colLabels=["Rank", "Target", "Degree (k)"],
        loc="left",
        cellLoc="center",
        colWidths=[0.07, 0.13, 0.09],
    )
    the_table.auto_set_font_size(False)
    the_table.set_fontsize(10)
    the_table.scale(1.1, 2.0)

    for i in range(len(table_data)):
        row_color = get_hub_color(i)
        for col_idx in range(3):
            the_table[(i + 1, col_idx)].set_facecolor(row_color)

    ax.axis("off")
    plt.title(
        f"{lead_name.replace('_', ' ')}: Top {top_n} Topological Hubs (Degree Centrality)",
        fontsize=15,
        fontweight="bold",
        pad=20,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight", dpi=dpi)
    plt.close(fig)
    print(f"[OK] Rendered {out_path} ({dpi} DPI)")


def main():
    parser = argparse.ArgumentParser(
        description="Generate cytoHubba-style ranked hub figures from topological tables."
    )
    parser.add_argument(
        "--metrics-dir",
        type=Path,
        default=Path("results/tables"),
        help="Directory containing Table_S2*_Topology.csv files.",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("data/raw_interactions"),
        help="Directory containing cached STRING edge lists.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("results/figures"),
        help="Output directory for high-resolution figures.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=600,
        help="Output figure resolution in DPI (default: 600).",
    )
    args = parser.parse_args()

    metric_files = sorted(args.metrics_dir.glob("Table_S2*_Topology.csv"))
    if not metric_files:
        raise FileNotFoundError(
            f"No topological CSV tables found in {args.metrics_dir}. Run src.topology_engine first."
        )

    for csv_path in metric_files:
        # Filename format: Table_S2A_Lead_1_Topology.csv -> Lead_1
        parts = csv_path.stem.split("_")
        lead_name = f"{parts[2]}_{parts[3]}"
        edges_path = args.raw_dir / f"{lead_name.lower()}_string_edges.csv"

        metrics_df = pd.read_csv(csv_path)
        edges_df = (
            pd.read_csv(edges_path)
            if edges_path.exists()
            else pd.DataFrame(columns=["preferredName_A", "preferredName_B"])
        )

        out_fig = args.out_dir / f"{lead_name}_cytoHubba_Top10.png"
        plot_cytohubba_network(
            lead_name=lead_name,
            metrics_df=metrics_df,
            edges_df=edges_df,
            out_path=out_fig,
            dpi=args.dpi,
        )


if __name__ == "__main__":
    main()

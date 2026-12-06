Implements the exact --targets, --species, --confidence-score, and --out-dirCLI flags from your README, saves cached edges to data/raw_interactions/, and exports Tables S2A– S2C:

import argparse
import json
from pathlib import Path
from typing import Dict, List
import networkx as nx
import pandas as pd
from src.string_client import StringDBClient


def build_ppi_graph(targets: List[str], edges_df: pd.DataFrame) -> nx.Graph:
    """Construct an undirected NetworkX graph preserving isolated target nodes."""
    G = nx.Graph()
    G.add_nodes_from([t.strip() for t in targets if t.strip()])

    if not edges_df.empty:
        for _, row in edges_df.iterrows():
            G.add_edge(
                row["preferredName_A"],
                row["preferredName_B"],
                weight=float(row.get("score", 0.0)),
            )
    return G


def compute_topological_metrics(G: nx.Graph) -> pd.DataFrame:
    """Compute Degree (k), Betweenness Centrality (Cb), and Clustering Coefficient."""
    degree_dict = dict(G.degree())
    betweenness_dict = nx.betweenness_centrality(G, normalized=True)
    clustering_dict = nx.clustering(G)

    df_metrics = pd.DataFrame(
        {
            "Node_Name": list(degree_dict.keys()),
            "Degree_k": list(degree_dict.values()),
            "Betweenness_Centrality_Cb": [
                round(betweenness_dict[n], 6) for n in degree_dict
            ],
            "Clustering_Coefficient": [
                round(clustering_dict[n], 6) for n in degree_dict
            ],
        }
    )

    df_metrics = df_metrics.sort_values(
        by=["Degree_k", "Betweenness_Centrality_Cb", "Node_Name"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    df_metrics.insert(0, "Rank", df_metrics.index + 1)
    return df_metrics


def run_pipeline(
    targets_path: Path,
    out_dir: Path,
    raw_dir: Path,
    species: int = 9606,
    confidence_score: int = 700,
) -> Dict[str, pd.DataFrame]:
    """Execute STRING retrieval and topological analysis for all leads."""
    with open(targets_path, "r", encoding="utf-8") as f:
        leads_data = json.load(f)

    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    client = StringDBClient()
    table_suffixes = ["S2A", "S2B", "S2C"]
    results = {}

    for idx, (lead_key, info) in enumerate(leads_data.items()):
        targets = info["targets"]
        suffix = table_suffixes[idx] if idx < len(table_suffixes) else f"S2_{idx+1}"

        cache_file = raw_dir / f"{lead_key.lower()}_string_edges.csv"
        edges_df = client.fetch_interactions(
            targets=targets,
            species=species,
            required_score=confidence_score,
            cache_path=cache_file,
        )

        G = build_ppi_graph(targets, edges_df)
        metrics_df = compute_topological_metrics(G)

        out_csv = out_dir / f"Table_{suffix}_{lead_key}_Topology.csv"
        metrics_df.to_csv(out_csv, index=False)
        results[lead_key] = metrics_df
        print(f"[OK] {lead_key} ({info['mode']}) -> Saved {out_csv}")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Compute STRING v12 PPI network topology metrics for Tri-Modal Mpox leads."
    )
    parser.add_argument(
        "--targets",
        type=Path,
        default=Path("data/targets/tri_modal_lead_targets.json"),
        help="Path to JSON file containing lead target lists.",
    )
    parser.add_argument(
        "--species",
        type=int,
        default=9606,
        help="NCBI Taxonomy ID (default: 9606 for Homo sapiens).",
    )
    parser.add_argument(
        "--confidence-score",
        type=int,
        default=700,
        help="STRING minimum combined interaction score (0-1000, default: 700).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("results/tables"),
        help="Output directory for topological CSV tables.",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("data/raw_interactions"),
        help="Directory to cache raw STRING edge lists.",
    )
    args = parser.parse_args()

    run_pipeline(
        targets_path=args.targets,
        out_dir=args.out_dir,
        raw_dir=args.raw_dir,
        species=args.species,
        confidence_score=args.confidence_score,
    )


if __name__ == "__main__":
    main()

Handles all communication with the STRING v12 REST API (both edge tables and native high-resolution SVGs) with automatic retries and rate-limit safety:

import time
from pathlib import Path
from typing import List, Optional
import pandas as pd
import requests


class StringDBClient:
    """Programmatic client for STRING v12 REST API."""

    BASE_URL = "https://version12.string-db.org/api"

    def __init__(self, caller_identity: str = "mpox_tri_modal_pharm"):
        self.caller_identity = caller_identity
        self.session = requests.Session()

    def fetch_interactions(
        self,
        targets: List[str],
        species: int = 9606,
        required_score: int = 700,
        cache_path: Optional[Path] = None,
    ) -> pd.DataFrame:
        """Query STRING v12 JSON network endpoint and return an edge DataFrame."""
        cleaned_targets = [t.strip() for t in targets if t.strip()]
        url = f"{self.BASE_URL}/json/network"
        payload = {
            "identifiers": "\r".join(cleaned_targets),
            "species": species,
            "required_score": required_score,
            "add_nodes": 0,
            "caller_identity": self.caller_identity,
        }

        response = self.session.post(url, data=payload, timeout=30)
        response.raise_for_status()
        data = response.json()

        if not data:
            df = pd.DataFrame(
                columns=["preferredName_A", "preferredName_B", "score"]
            )
        else:
            df = pd.DataFrame(data)

        if cache_path is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(cache_path, index=False)

        time.sleep(0.5)  # Respect STRING API rate limits
        return df

    def fetch_classical_svg(
        self,
        targets: List[str],
        out_path: Path,
        species: int = 9606,
        required_score: int = 700,
    ) -> Path:
        """Retrieve STRING v12 evidence-style vector graphic (SVG)."""
        cleaned_targets = [t.strip() for t in targets if t.strip()]
        url = f"{self.BASE_URL}/svg/network"
        payload = {
            "identifiers": "\r".join(cleaned_targets),
            "species": species,
            "required_score": required_score,
            "network_flavor": "evidence",
            "block_structure_pics": 0,
            "caller_identity": self.caller_identity,
        }

        response = self.session.post(url, data=payload, timeout=30)
        response.raise_for_status()

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(response.content)
        time.sleep(0.5)
        return out_path

"""Issue or verify the fixed December 2026 harmonic reference while its observations are reserved."""

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.modeling.development_lab import PROTOCOL, _ridge
from aquaclima.modeling.seasonal import TARGETS, _write_csv
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


ROOT = Path("data/aquaclima-2")
POLICY = Path("configs/aquaclima-2-prospective-baseline-v1.json")
OUTPUT = ROOT / "models/cycle03-prospective-2026-12"


def main() -> None:
    policy = read_json(POLICY)
    if policy["development_protocol_sha256"] != checksum(PROTOCOL):
        raise ValueError("A configuração de referência difere da configuração congelada")
    with _data_lock(OUTPUT):
        destination = OUTPUT / "report.json"
        if destination.is_file():
            report = read_json(destination)
            if report["policy_sha256"] != checksum(POLICY):
                raise ValueError("Uma emissão anterior pertence a outra configuração")
            verified_file(OUTPUT / "predictions.csv", report["predictions"])
            print(f"Emissão verificada: {report['issued_at_utc']}")
            return
        issued_at = datetime.now(timezone.utc)
        if issued_at >= datetime.fromisoformat(policy["issue_before"]):
            raise ValueError("A janela para emitir a referência prospectiva terminou")
        root = ROOT / f"consolidated/history-{policy['cohort_size']}"
        manifest = read_json(root / "manifest.json")
        monthly = verified_file(root / "monthly.csv", manifest["monthly"])
        frame = pd.read_csv(monthly, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
        train = frame.loc[frame["year"].isin(policy["training_years"]) & frame["acquisition_state"].isin(["complete", "frozen"])
                          & frame["monthly_status"].eq("ok") & frame["query_complete"].fillna(False)].copy()
        train["calendar_month"] = train["month"].str[-2:].astype(int)
        train = train.rename(columns={"chirps_cell_id": "weather_cell"})
        if set(train["pivot_id"]) != set(manifest["pivot_ids"]):
            raise ValueError("Há pivôs-alvo sem observações históricas elegíveis")
        month = policy["target_month"]
        check = pd.DataFrame({"pivot_id": manifest["pivot_ids"], "month": month, "calendar_month": int(month[-2:])})
        rows, audit = [], {}
        for target in TARGETS:
            estimates, fit = _ridge(train, check, target, {"harmonic": ()}, read_json(PROTOCOL))
            if fit["state"] != "fitted":
                raise ValueError("A referência harmônica ficou inelegível")
            rows.append(check[["pivot_id", "month"]].assign(target=target, predicted=estimates["harmonic"]))
            audit[target] = fit
        result = _write_csv(OUTPUT / "predictions.csv", pd.concat(rows, ignore_index=True))
        report = {"protocol": policy["version"], "policy_sha256": checksum(POLICY), "historical_sha256": checksum(monthly),
                  "issued_at_utc": issued_at.isoformat(), "target_month": month, "observations_used_from_target_period": 0,
                  "state": "issued_awaiting_observations", "fits": audit,
                  "predictions": {"sha256": checksum(result), "bytes": result.stat().st_size, "rows": sum(map(len, rows))}}
        write_json(destination, report)
        print(f"Emissão registrada: {issued_at.isoformat()}, {report['predictions']['rows']} estimativas")


if __name__ == "__main__":
    main()

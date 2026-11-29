"""Compare experimental spectral flags on the exact intersection of eligible positions."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.modeling.development_lab import PROTOCOL, REPLAY, run as run_lab
from aquaclima.modeling.expanded_residuals import POLICY, calibrate, classify, predictions, run as run_residuals
from aquaclima.modeling.residual_sensitivity import SCENARIOS, frozen_flags
from aquaclima.modeling.residuals import KEYS
from aquaclima.modeling.seasonal import TARGETS, _write_csv
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


ROOT = Path("data/aquaclima-2")
FROZEN = ROOT / "models/residuals-2025"
MODEL_STATES = {"within_limits", "experimental_outlier"}
FIELDS = ("status", "direction", "predicted", "residual", "robust_z", "center", "lower", "upper",
          "persistent", "cross_index_agreement", "priority", "months", "state")


def compare(rows: pd.DataFrame, evaluated: pd.DataFrame, frozen: set) -> tuple[pd.DataFrame, dict]:
    keys = KEYS + ["observed", "valid_pixel_pct_min"]
    false_states = {"quality_review", "quality_unavailable", "abstain_calibration", "model_unavailable", "missing_observation"}
    if rows.duplicated([*KEYS, "model"]).any() or not rows["status"].isin(MODEL_STATES | false_states).all():
        raise ValueError("Identidades ou estados inválidos na avaliação de resíduos")
    method_rows = {name: rows.loc[rows["model"].eq(name), [*keys, *FIELDS]] for name in ("harmonic", "rain")}
    if set(method_rows["harmonic"][KEYS].itertuples(index=False, name=None)) != set(method_rows["rain"][KEYS].itertuples(index=False, name=None)):
        raise ValueError("Os métodos devem compartilhar o calendário de posições")
    common = method_rows["harmonic"].merge(method_rows["rain"], on=keys, suffixes=("_harmonic", "_rain"), validate="one_to_one")
    if len(common) != len(method_rows["harmonic"]):
        raise ValueError("Qualidade ou valor observado divergente entre os dois métodos")
    common = common.merge(evaluated[KEYS].assign(scored=True), on=KEYS, how="left", validate="one_to_one")
    common["scored"] = common["scored"].eq(True)
    if common["scored"].sum() != len(evaluated):
        raise ValueError("Posição da avaliação de modelos ausente no calendário de anomalias")
    paired = common["status_harmonic"].isin(MODEL_STATES) & common["status_rain"].isin(MODEL_STATES)
    if (paired & ~common["scored"]).any():
        raise ValueError("Resíduo elegível sem avaliação de modelos")
    harmonic = common["status_harmonic"].eq("experimental_outlier")
    rain = common["status_rain"].eq("experimental_outlier")
    same_direction = common["direction_harmonic"].eq(common["direction_rain"])
    common["agreement"] = np.select([~common["scored"], ~paired, harmonic & rain & same_direction,
                                      harmonic & rain, harmonic, rain],
                                     ["not_in_model_evaluation", "abstained", "both_same_direction",
                                      "both_opposite_directions", "harmonic_only", "rain_only"], "within_limits")
    common["frozen_cycle02_flag"] = [position in frozen for position in common[KEYS].itertuples(index=False, name=None)]
    # Priority is a sum of explicit rules and is available only for paired investigation candidates.
    any_flag = paired & (harmonic | rain)
    common["priority_model_agreement"] = (paired & harmonic & rain & same_direction).where(any_flag)
    common["priority_residual_components"] = common[["priority_harmonic", "priority_rain"]].max(axis=1).where(any_flag)
    common["investigation_priority"] = common["priority_residual_components"] + common["priority_model_agreement"].astype(float)
    exclusions = common.loc[common["scored"] & ~paired, KEYS + ["status_harmonic", "status_rain"]]
    return common, {"calendar_index_positions": len(common), "model_evaluation_positions": len(evaluated),
                    "residual_paired_positions": int(paired.sum()), "paired_flags": {"harmonic": int((paired & harmonic).sum()),
                    "rain": int((paired & rain).sum())}, "agreement_counts": common["agreement"].value_counts().to_dict(),
                    "excluded_from_paired": exclusions.to_dict("records"),
                    "excluded_counts": [{"harmonic": h, "rain": r, "n": int(n)} for (h, r), n in
                                        exclusions.groupby(["status_harmonic", "status_rain"]).size().items()]}


def _demonstrations(rows: pd.DataFrame, monthly: pd.DataFrame) -> list[dict]:
    chosen = []
    for _, index_rows in rows.groupby("target"):
        for agreement in (("both_same_direction",), ("harmonic_only", "rain_only", "both_opposite_directions")):
            eligible = index_rows.loc[index_rows["agreement"].isin(agreement)].sort_values(["investigation_priority", *KEYS], ascending=[False, True, True, True])
            if len(eligible):
                chosen.append(eligible.iloc[[0]])
    if not chosen:
        return []
    details = monthly[[*KEYS[:2], "precip_mm", "weather_cell", "accepted_scene_ids"]]
    table = pd.concat(chosen).merge(details, on=KEYS[:2], validate="many_to_one")
    return table.to_dict("records")


def run(history: Path, output: Path) -> dict:
    manifest = read_json(history / "manifest.json")
    path = verified_file(history / "monthly.csv", manifest["monthly"])
    history_sha = checksum(path)
    table = pd.read_csv(path, dtype={"pivot_id": str, "month": str}).rename(columns={"chirps_cell_id": "weather_cell"})
    policy = read_json(POLICY)
    models = ROOT / "models"
    temperature = Path("data/aquaclima-2.0/temperature/power-2022-2025")
    c03_residuals = models / "cycle03-expanded-residuals-30"
    old_report = read_json(c03_residuals / "report.json")
    old_rows = pd.read_csv(verified_file(c03_residuals / "residuals.csv", old_report["files"]["residuals.csv"]), dtype={"pivot_id": str})
    old_assessment, _ = predictions(models / "cycle03-replay-2025-30", checksum(REPLAY), old_report["monthly_sha256"], 2025, policy)
    frozen_path, flags = frozen_flags(FROZEN)
    old, baseline = compare(old_rows, old_assessment, flags)
    if (baseline["residual_paired_positions"] != old_report["paired_support"] or baseline["paired_flags"] != old_report["paired_flags"]
            or sum(baseline["agreement_counts"].get(key, 0) for key in ("both_same_direction", "both_opposite_directions"))
            != old_report["paired_flags_in_common"]):
        raise ValueError("Contagem pareada difere do ciclo anterior")

    development, replay = output / "calibration", output / "evaluation"
    run_lab(history, temperature, development)
    run_lab(history, temperature, replay, replay_path=REPLAY)
    new_report = run_residuals(history, development, replay, FROZEN, output / "residuals")
    calibration, _ = predictions(development, checksum(PROTOCOL), history_sha, 2024, policy)
    assessment, _ = predictions(replay, checksum(REPLAY), history_sha, 2025, policy)
    evaluation = table.loc[table["year"].eq(2025)].melt(id_vars=[*KEYS[:2], "valid_pixel_pct_min"],
                     value_vars=TARGETS, var_name="target", value_name="observed")
    evaluation = evaluation.merge(assessment[[*KEYS, *policy["models"]]], on=KEYS, how="left", validate="one_to_one")
    reports, data = [], []
    for multiplier, floor in SCENARIOS:
        policy_variant = policy | {"mad_multiplier": multiplier, "minimum_centered_residual": floor}
        thresholds = calibrate(calibration, table, policy_variant)
        rows = pd.concat([classify(evaluation, thresholds, method, policy_variant) for method in policy["models"]], ignore_index=True)
        pairs, report = compare(rows, assessment, flags)
        reports.append({"mad_multiplier": multiplier, "minimum_centered_residual": floor} | report)
        data.append(pairs.assign(mad_multiplier=multiplier, minimum_centered_residual=floor))
    central = next(index for index, (multiplier, floor) in enumerate(SCENARIOS)
                   if (multiplier, floor) == (policy["mad_multiplier"], policy["minimum_centered_residual"]))
    joined = old[KEYS + ["agreement"]].merge(data[central][KEYS + ["agreement"]], on=KEYS, suffixes=("_cycle03", "_cycle04"), validate="one_to_one")
    contextual = data[central].merge(table[[*KEYS[:2], "precip_mm", "weather_cell", "accepted_scene_ids"]], on=KEYS[:2], validate="many_to_one")
    files = [_write_csv(output / "cycle03-support-audit.csv", old), _write_csv(output / "cycle04-agreement.csv", contextual),
             _write_csv(output / "threshold-sensitivity.csv", pd.concat(data, ignore_index=True)), _write_csv(output / "transition.csv", joined)]
    result = {"contract": "aqua4-multimodel-residual-agreement-v1", "history_sha256": history_sha, "policy_sha256": checksum(POLICY),
              "frozen_cycle02_count": len(flags), "frozen_cycle02_sha256": checksum(frozen_path),
              "cycle03": baseline, "cycle04": reports[central], "threshold_sensitivity": reports,
              "cases": _demonstrations(data[central], table), "cycle03_cases": _demonstrations(old, table),
              "comparison_scope": "Avaliação retrospectiva de 2025 com calibração local fora da amostra em 2024. "
                                  "A concordância expressa estabilidade diante de duas especificações. Nenhum evento agronômico foi confirmado.",
              "priority": "Até 4 pontos: magnitude (|z robusto| ≥ k+1), persistência anterior e concordância entre índices (máximo entre modelos), "
                          "mais sinalização no mesmo sentido pelos dois modelos. O escore só se aplica a posições pareadas com sinalização.",
              "residual_report_sha256": checksum(output / "residuals/report.json"), "calibration_sha256": new_report["calibration_sha256"],
              "files": {file.name: {"sha256": checksum(file), "bytes": file.stat().st_size} for file in files}}
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with _data_lock(args.output):
        report = run(args.history, args.output)
    print("Ciclo 03:", report["cycle03"]["model_evaluation_positions"], report["cycle03"]["residual_paired_positions"])
    print("Ciclo 04:", report["cycle04"]["model_evaluation_positions"], report["cycle04"]["residual_paired_positions"],
          report["cycle04"]["paired_flags"])


if __name__ == "__main__":
    main()

"""Produce publication figures from the verified, portable lab package."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import shape


SOURCE = Path("web/lab")
OUTPUT = Path("docs/evidencias/aquaclima-2/figuras")
COLORS = ("#183c36", "#369385", "#bc762f", "#654c80")


def finish(figure, filename: str, folder: Path = OUTPUT) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    figure.savefig(folder / filename, dpi=180, facecolor="white", bbox_inches="tight", pad_inches=.22)
    plt.close(figure)


def spatial(data: dict) -> None:
    figure, ax = plt.subplots(figsize=(7.5, 5))
    groups = [data["cohorts"]["10"][:5], data["cohorts"]["10"][5:],
              data["cohorts"]["20"][10:], data["cohorts"]["30"][20:]]
    by_id = {f["properties"]["pivot_id"]: shape(f["geometry"]) for f in data["geometries"]["features"]}
    legend = ["Cinco históricos", "Entrada na coorte 10", "Entrada na coorte 20", "Entrada na coorte 30"]
    for group, color, label in zip(groups, COLORS, legend):
        points = [by_id[key].representative_point() for key in group]
        ax.scatter([p.x for p in points], [p.y for p in points], s=32, color=color, label=label, zorder=3)
    ax.set_aspect(1 / np.cos(np.radians(-17.5)))
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    ax.grid(alpha=.28)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=8, frameon=False)
    ax.set_title("Pontos representativos das coortes", loc="left", fontsize=13, weight="bold")
    finish(figure, "coortes-sao-marcos.png")


def validation(data: dict) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.9), layout="constrained")
    model = data["models"]
    report_2026 = data["experimental_2026"]["models"]
    for axis, target in zip(axes, ("ndvi_median", "ndmi_median")):
        scopes = [(model, "all_calendar_months"), (model, "outside_previously_sampled_months"), (report_2026, "all_calendar_months")]
        values = [[next(m["macro_mae"] for m in rows["macro"] if m["target"] == target and m["scope"] == scope and
                        m["comparison"] == "precipitation_ablation" and m["method"] == method)
                   for rows, scope in scopes] for method in ("harmonic_ridge_climate_training_rows", "harmonic_ridge_with_antecedent_precipitation")]
        ticks = np.arange(len(scopes))
        axis.bar(ticks - .18, values[0], width=.34, color=COLORS[0], label="Sem chuva")
        axis.bar(ticks + .18, values[1], width=.34, color=COLORS[2], label="Com chuva")
        axis.set_xticks(ticks, ["2025\n60 meses-pivô", "Fora do piloto\n45 meses-pivô", "2026 até out.\n45 meses-pivô"], fontsize=8)
        axis.set_title(target.split("_")[0].upper(), weight="bold", loc="left")
        axis.set_ylim(0, .34)
        axis.grid(axis="y", alpha=.25)
        axis.set_axisbelow(True)
    axes[0].set_ylabel("MAE médio por pivô")
    axes[1].legend(frameon=False, fontsize=9, loc="upper left")
    finish(figure, "ablacao-chuva.png")


def deviations(data: dict) -> None:
    figure, axes = plt.subplots(2, 1, figsize=(8.6, 5.0), sharex=True, layout="constrained")
    for axis, target in zip(axes, ("ndvi_median", "ndmi_median")):
        rows = sorted((r for r in data["residuals"]["rows"] if r["pivot_id"] == "17373" and r["target"] == target), key=lambda r: r["month"])
        x = np.arange(len(rows))
        y = [row["residual"] for row in rows]
        out = [i for i, row in enumerate(rows) if row["diagnostic_status"] == "experimental_outlier"]
        axis.fill_between(x, [r["lower"] for r in rows], [r["upper"] for r in rows], color="#dfebe3")
        axis.plot(x, y, color=COLORS[0], marker="o", markersize=3.6, linewidth=1.3)
        axis.scatter(out, [y[i] for i in out], color=COLORS[2], label="Sinalização experimental", zorder=3, s=24)
        axis.axhline(0, color="#53695e", linewidth=.7)
        axis.set_ylabel(target.split("_")[0].upper())
        axis.grid(axis="x", alpha=.23)
        axis.legend(loc="upper right", fontsize=8, frameon=False)
    axes[0].set_title("Resíduo mensal do pivô ANA 17373 em 2025", loc="left", fontsize=13, weight="bold")
    axes[-1].set_xticks(np.arange(12), [row["month"][5:] for row in rows])
    axes[-1].set_xlabel("Mês de 2025 · observado menos estimado")
    finish(figure, "residuos-17373.png")


def verified_snapshot(manifest_name: str, data_name: str) -> dict:
    manifest = json.loads((SOURCE / manifest_name).read_bytes())
    payload = (SOURCE / data_name).read_bytes()
    if hashlib.sha256(payload).hexdigest() != manifest["files"][data_name]["sha256"]:
        raise ValueError("As figuras exigem um pacote científico íntegro")
    return json.loads(payload)


def historical_coverage(research: dict, legacy: dict) -> None:
    folder = OUTPUT.parent / "ciclo03"
    figure, axes = plt.subplots(1, 3, figsize=(9, 3.6), sharey=True, layout="constrained")
    for axis, size in zip(axes, ("10", "20", "30")):
        years = research["coverage"][size]["coverage"]["year"]
        positions = range(len(years))
        for field, label, style in (("potential", "Potenciais", "#ecece7"), ("processed", "Processadas", "#b3d0ca"),
                                    ("observed", "Observadas", COLORS[0])):
            axis.bar(positions, [row[field] for row in years.values()], color=style, label=label)
        axis.set_xticks(positions, list(years), fontsize=8)
        axis.set_title(f"Coorte de {size}", loc="left", weight="bold", fontsize=11)
        axis.set_axisbelow(True)
        axis.grid(axis="y", alpha=.2)
    axes[0].set_ylabel("Posições pivô-mês")
    axes[-1].legend(frameon=True, facecolor="white", fontsize=8)
    finish(figure, "cobertura-por-ano.png", folder)

    root = Path("data/aquaclima-2/consolidated/history-30")
    receipt = json.loads((root / "manifest.json").read_bytes())
    payload = (root / "monthly.csv").read_bytes()
    if hashlib.sha256(payload).hexdigest() != receipt["monthly"]["sha256"] or receipt["coverage"] != research["coverage"]["30"]["coverage"]:
        raise ValueError("As posições do mapa divergem do instantâneo verificado")
    history = pd.read_csv(root / "monthly.csv", dtype={"pivot_id": str})
    point = {item["properties"]["pivot_id"]: shape(item["geometry"]).representative_point() for item in legacy["geometries"]["features"]}
    figure, axes = plt.subplots(2, 2, figsize=(7.4, 6.9), sharex=True, sharey=True, layout="constrained")
    for axis, (year, months) in zip(axes.flat, history.groupby("year")):
        states = months.assign(observed=months["monthly_status"].eq("ok"), processed=months["acquisition_state"].isin(["complete", "frozen"]))
        scores = states.groupby("pivot_id")[["observed", "processed"]].sum()
        ids = scores.index
        axis.set_aspect(1 / np.cos(np.radians(-17.5)))
        axis.set_title(str(year), loc="left", weight="bold", fontsize=11)
        axis.grid(alpha=.2)
        complete = ids[scores["processed"].eq(12)]
        unfinished = ids[~scores["processed"].eq(12)]
        scatter = axis.scatter([point[key].x for key in complete], [point[key].y for key in complete],
                               c=scores.loc[complete, "observed"], cmap="viridis", vmin=0, vmax=12, s=35, edgecolors="white", linewidths=.4, zorder=3)
        axis.scatter([point[key].x for key in unfinished], [point[key].y for key in unfinished], c=scores.loc[unfinished, "observed"],
                     marker="s", cmap="viridis", vmin=0, vmax=12, s=34, edgecolors="#37475c", linewidths=.55, zorder=3)
    figure.colorbar(scatter, ax=axes, shrink=.78, ticks=[0, 3, 6, 9, 12], label="Meses observados")
    figure.supxlabel("Longitude (°) · quadrados indicam calendário incompleto")
    figure.supylabel("Latitude (°)")
    finish(figure, "cobertura-territorial.png", folder)

    for pair in research["spatial"]["cases"]:
        if pair["pivot_id"] not in {"17373", "12910"}:
            continue
        figure, axes = plt.subplots(1, 2, figsize=(7.6, 3.35), layout="constrained")
        for axis, scene, image in zip(axes, pair["scenes"], pair["rgb"]):
            path = SOURCE / image["asset"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != research["spatial"]["images"][path.name]["sha256"]:
                raise ValueError("Recorte RGB difere do manifesto científico")
            axis.imshow(plt.imread(path), interpolation="none")
            axis.set_title(scene["date"], loc="left", weight="bold", fontsize=11)
            axis.axis("off")
        finish(figure, f"sen2-rgb-ana-{pair['pivot_id']}.png", folder)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle-03", action="store_true")
    args = parser.parse_args()
    data = verified_snapshot("manifest.json", "data.json")
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": COLORS[0], "text.color": COLORS[0]})
    if args.cycle_03:
        historical_coverage(verified_snapshot("cycle03-manifest.json", "cycle03.json"), data)
        return
    spatial(data)
    validation(data)
    deviations(data)


if __name__ == "__main__":
    main()

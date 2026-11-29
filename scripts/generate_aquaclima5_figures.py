"""Render final presentation figures from the frozen web inventories."""

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from PIL import Image
from shapely.geometry import shape

from aquaclima.storage.http import checksum


BASE = Path("web/lab")
OUTPUT = Path("docs/ciclo05/figuras")
INK, BLUE, MUTED, LINE, ORANGE = "#142e3a", "#176c81", "#435d67", "#d1dee2", "#a4522b"


def verified(subdir, name):
    root = BASE / subdir
    record = json.loads((root / "manifest.json").read_bytes())["files"][name]
    path = root / name
    if checksum(path) != record["sha256"]:
        raise ValueError(f"Figura não corresponde ao inventário: {name}")
    return path


def read(subdir, name):
    return json.loads(verified(subdir, name).read_bytes())


def export(figure, name):
    figure.savefig(OUTPUT / name, dpi=190, facecolor="white", bbox_inches="tight", pad_inches=.14)
    plt.close(figure)


def territories():
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.7), layout="constrained")
    basin = shape(read("cycle05", "climate.json")["basin"]["geometry"])
    for axis, key, label, kilometers in zip(axes, ("sao-marcos", "guadalupe"), ("São Marcos", "Guadalupe"), (20, 3), strict=True):
        entries = read("cycle05", f"{key}.geojson")["features"]
        geometries = [shape(feature["geometry"]) for feature in entries]
        lon = [geometry.centroid.x for geometry in geometries]
        lat = [geometry.centroid.y for geometry in geometries]
        if key == "sao-marcos":
            for part in getattr(basin, "geoms", [basin]):
                xs, ys = part.exterior.xy
                axis.fill(tuple(xs), tuple(ys), facecolor="#eef4f4", edgecolor="#a8bcc1", linewidth=1, zorder=1)
        axis.scatter(lon, lat, s=27, c=BLUE if key == "sao-marcos" else ORANGE, edgecolors="white", linewidths=.65, zorder=4)
        axis.set_title(f"{label}  ·  {len(entries)} pivôs", loc="left", fontsize=14, fontweight="bold")
        axis.set_xlabel("Longitude (°)")
        axis.set_ylabel("Latitude (°)")
        axis.grid(alpha=.35, zorder=0)
        axis.set_aspect(1 / math.cos(math.radians(sum(lat) / len(lat))), adjustable="datalim")
        axis.text(.94, .95, "N ↑", transform=axis.transAxes, ha="right", va="top", fontweight="bold")
        x0,x1 = axis.get_xlim()
        y0,y1 = axis.get_ylim()
        y = y0 + .07 * (y1 - y0)
        x = x0 + .06 * (x1 - x0)
        length = kilometers / (111.32 * math.cos(math.radians((y0+y1)/2)))
        axis.plot([x,x+length], [y,y], color=INK, linewidth=2.8)
        axis.text(x, y + .02*(y1-y0), f"{kilometers} km", fontsize=9, va="bottom")
    export(figure, "territorios.png")


def coverage(data):
    figure, axis = plt.subplots(figsize=(8.8, 3.25), layout="constrained")
    table = data["coverage"]["cycle04"]["year"]
    years, values = list(table), [item["observed"] for item in table.values()]
    full = [item["potential"] for item in table.values()]
    axis.bar(years, full, color="#e6eef0", width=.55)
    bars = axis.bar(years, values, color=[ORANGE, BLUE, BLUE, BLUE], width=.55)
    axis.bar_label(bars, labels=[f"{seen}/{total}" for seen,total in zip(values,full,strict=True)], padding=5, fontweight="bold")
    axis.set(ylim=(0,397), ylabel="Posições pivô–mês")
    axis.spines[["right","top"]].set_visible(False)
    axis.grid(axis="y", alpha=.25)
    export(figure, "cobertura.png")


def transfer(data):
    replay = read("cycle04", "models-replay.json")["metrics"]
    regional = data["regional"]["metrics"]
    fig, ax = plt.subplots(figsize=(8.8, 3.6), layout="constrained")
    series = []
    for label, group in (("São Marcos · replay 2025",[r for r in replay if r["comparison"] == "linear" and r["scenario"] == "A_temporal"]),
                         ("Guadalupe · transferência direta",regional)):
        joined = {(r["target"],r["method"]):r for r in group if r["level"] == "pooled"}
        deltas = []
        for index in ("ndvi_median", "ndmi_median"):
            base, rain = (joined[(index,method)] for method in ("harmonic","rain"))
            if base["n"] != rain["n"]:
                raise ValueError("O contraste exige suporte comum")
            deltas.append(round(rain["mae"],4)-round(base["mae"],4))
        series.append((f'{label} (N={base["n"]})',deltas))
    for i, (label, deltas) in enumerate(series):
        bars = ax.barh([0+i*.35,1+i*.35], deltas, height=.26, label=label, color=(ORANGE,BLUE)[i])
        ax.bar_label(bars, labels=[f"{value:+.4f}".replace('.', ',') for value in deltas], padding=3, fontsize=10)
    ax.axvline(0,color=MUTED,linewidth=1)
    ax.set(yticks=[.175,1.175], yticklabels=["NDVI","NDMI"], xlim=(-.012,.012),xlabel="Δ MAE · chuva menos harmônica (adimensional)")
    ax.spines[["right","top","left"]].set_visible(False)
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1),ncol=2,frameon=False,fontsize=9)
    export(fig,"transferencia.png")


def orbital(data):
    pair = data["orbital"]
    display = read("cycle05", "orbital-display.json")["ndvi"]
    fig, axes = plt.subplots(1,4,figsize=(11,3.4),layout="constrained")
    paths = [verified("cycle04", f'orbital/{r["asset"]}') for r in pair["rgb"]]
    paths.extend((verified("cycle04", f'orbital/{pair["products"]["ndvi"]["difference"]}'),verified("cycle05",display["asset"])))
    labels = [f'{scene["date"]} · RGB' for scene in pair["scenes"]] + ["Δ NDVI · fixa", "Δ NDVI · complementar"]
    for i,(ax,path,label) in enumerate(zip(axes,paths,labels,strict=True)):
        with Image.open(path) as png:
            ax.imshow(png, interpolation="nearest")
        ax.set_title(label,fontsize=11,fontweight="bold")
        ax.set(xticks=[],yticks=[])
        ax.set_facecolor("#ebf0f2")
        if i == 0:
            ax.plot([3,8],[38,38], color=INK, linewidth=2.6)
            ax.text(3,37,"100 m",fontsize=8)
        if i > 1:
            limit = .4 if i == 2 else display["limit"]
            mapper = plt.cm.ScalarMappable(norm=Normalize(-limit,limit),cmap="PuOr")
            bar = fig.colorbar(mapper, ax=ax, location="bottom", fraction=.065, pad=.06, ticks=[-limit,0,limit])
            bar.ax.tick_params(labelsize=9)
    export(fig,"orbital.png")


def main():
    plt.rcParams.update({"font.family":"DejaVu Sans","text.color":INK,"axes.labelcolor":INK,"xtick.color":MUTED,"ytick.color":MUTED,"axes.edgecolor":LINE})
    OUTPUT.mkdir(parents=True,exist_ok=True)
    summary = read("cycle04","summary.json")
    territories()
    coverage(summary)
    transfer(summary)
    orbital(summary)


if __name__ == "__main__":
    main()

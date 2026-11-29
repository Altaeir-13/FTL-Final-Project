"""Smoke test the scientific Streamlit panels from the intended package location."""

import argparse
import json
import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"


def run(path):
    app = AppTest.from_file(str(path.resolve(strict=True)), default_timeout=30).run()

    def choose(label, value):
        next(item for item in app.sidebar.selectbox if item.label == label).select(value).run()
        assert not app.exception and not app.error, (value, app.exception, app.error)

    coverage = []
    for mode in ("Cena comum de julho de 2025", "Série anual 2025", "Experimento 2026", "Desenvolvimento · Ciclo 03"):
        choose("Conjunto",mode)
        assert app.dataframe, mode
        coverage.append(mode)
    choose("Conjunto","Observatório e experimentos · Ciclo 04")
    for panel in ("Cobertura", "Modelos", "Anomalias", "Observatório 2026", "Centro orbital", "Sentinel-1", "Guadalupe"):
        choose("Área do Ciclo 04",panel)
        assert app.dataframe, panel
        coverage.append(panel)
    return {"passed": len(coverage), "panels": coverage}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app",type=Path)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    report = json.dumps(run(args.app),ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(report,encoding="utf-8")
    print(report)

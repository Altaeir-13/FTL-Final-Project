"""Local scientific companion for the verified AquaClima 2.0 data package."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "web/lab"
if not PACKAGE.is_dir():
    PACKAGE = ROOT.parent / "offline/FTL-Final-Project/lab"
PERIODS = {"Cena comum de julho de 2025": "common", "Série anual 2025": "monthly_2025",
           "Experimento 2026": "experimental_2026"}
TARGETS = {"NDVI": "ndvi_median", "NDMI": "ndmi_median"}


def read_package(data_file="data.json", manifest_file="manifest.json", contract="aquaclima-lab-1") -> tuple[dict, str]:
    manifest = json.loads((PACKAGE / manifest_file).read_bytes())
    contents = (PACKAGE / data_file).read_bytes()
    digest = hashlib.sha256(contents).hexdigest()
    if (manifest["contract"] != contract or manifest["files"][data_file] !=
            {"bytes": len(contents), "sha256": digest}):
        raise ValueError("Falha de integridade no pacote científico do laboratório")
    return json.loads(contents), digest


def research(target: str) -> None:
    try:
        data, digest = read_package("cycle03.json", "cycle03-manifest.json", "aquaclima-cycle03-v1")
    except (OSError, KeyError, ValueError) as error:
        st.error(str(error))
        return
    size = st.sidebar.selectbox("Coorte da cobertura", ("10", "20", "30"), index=1)
    coverage = data["coverage"][size]["coverage"]
    st.subheader("Cobertura histórica")
    columns = ["potential", "processed", "observed", "gaps", "accepted_pivot_scene_pairs", "accepted_scene_ids"]
    st.dataframe(pd.DataFrame.from_dict(coverage["year"], orient="index")[columns], width="stretch")
    with st.expander("Cobertura por célula CHIRPS"):
        st.dataframe(pd.DataFrame.from_dict(coverage["chirps_cell_id"], orient="index")[columns], width="stretch")
    with st.expander("Série histórica por pivô"):
        series_pivot = st.selectbox("Pivô da série histórica", sorted(coverage["pivot_id"]))
        months = pd.DataFrame(row for row in data["history"]["positions"] if row["pivot_id"] == series_pivot)
        st.dataframe(months[["month", "acquisition_state", target, "precip_mm", "n_accepted_scenes", "valid_pixel_pct_min"]],
                     width="stretch", hide_index=True)
        st.caption("Precipitação CHIRPS Final em mm, estimada para a célula meteorológica correspondente.")
    model = data["development"]
    st.subheader(f'Desenvolvimento · {model["cohort_size"]} pivôs')
    st.caption("Comparação retrospectiva no período 2022–2024, com as mesmas observações em cada contraste.")
    metrics = pd.DataFrame(model["metrics"])
    metrics = metrics.loc[metrics["target"].eq(target)]
    scenario = st.selectbox("Protocolo", list(metrics["scenario"].unique()))
    metrics = metrics.loc[metrics["scenario"].eq(scenario)]
    comparison = st.selectbox("Comparação", list(metrics["comparison"].unique()))
    metrics = metrics.loc[metrics["comparison"].eq(comparison)]
    level = st.selectbox("Agregação", list(metrics["level"].unique()))
    columns = ["group", "method", "n", "mae", "rmse", "bias_observed_minus_estimate", "r2"]
    if level == "pooled":
        columns += ["pivot_macro_mae", "cell_macro_mae"]
    visible = metrics.loc[metrics["level"].eq(level), columns]
    st.dataframe(visible, width="stretch", hide_index=True)
    predictions = pd.DataFrame(model["predictions"])
    rows = predictions.loc[predictions["target"].eq(target) & predictions["scenario"].eq(scenario) & predictions["comparison"].eq(comparison)]
    if not rows.empty:
        pivot = st.selectbox("Pivô ANA", sorted(rows["pivot_id"].unique()))
        method = st.selectbox("Modelo da curva", list(visible["method"].unique()))
        st.line_chart(rows.loc[rows["pivot_id"].eq(pivot)].sort_values("month"), x="month", y=["observed", method])
    export = visible.assign(protocol=model["protocol"], cohort_size=model["cohort_size"], scenario=scenario, comparison=comparison, target=target)
    st.download_button("Baixar métricas do contraste", export.to_csv(index=False).encode("utf-8"),
                       file_name="aquaclima-ciclo03-metricas.csv", mime="text/csv")
    coefficients = pd.DataFrame(model["standardized_coefficients"])
    if not coefficients.empty:
        coefficients = coefficients.loc[coefficients["target"].eq(target) & coefficients["scenario"].eq(scenario)
                                         & coefficients["comparison"].eq(comparison)]
        if not coefficients.empty:
            with st.expander("Coeficientes meteorológicos"):
                st.caption("Efeito estimado por desvio-padrão no ajuste, com dispersão entre partições.")
                st.dataframe(coefficients[["method", "variable", "fits", "positive", "median", "p25", "p75"]], hide_index=True, width="stretch")
    with st.expander("Sensibilidade dos resíduos · 2025"):
        residuals = data["residual_sensitivity"]
        st.caption(f'Calibração de 2024 · {residuals["preserved_flags"]} sinalizações históricas preservadas.')
        scenarios = [{key: row[key] for key in ("model", "mad_multiplier", "absolute_floor")} | row["counts"] for row in residuals["scenarios"]]
        st.dataframe(pd.DataFrame(scenarios), hide_index=True, width="stretch")
    replay = data.get("replay_2025")
    if replay:
        with st.expander("Reavaliação retrospectiva de 2025"):
            st.caption("Ajuste em 2022–2024, avaliação em observações já exploradas no Ciclo 02.")
            paired = pd.DataFrame(replay["metrics"])
            rows = paired.loc[paired["target"].eq(target) & paired["comparison"].eq("combined_ablation")]
            st.dataframe(rows[["method", "n", "mae", "rmse", "pivot_macro_mae"]], hide_index=True, width="stretch")
    for title, key in (("Regularização Elastic Net", "elastic_net"), ("Métricas da coorte de 30", "development_30")):
        experiment = data.get(key)
        if experiment:
            paired = pd.DataFrame(experiment["metrics"])
            paired = paired.loc[paired["target"].eq(target) & paired["scenario"].eq(scenario)]
            if key == "development_30":
                paired = paired.loc[paired["comparison"].eq(comparison)]
            with st.expander(title):
                st.caption(experiment["protocol"])
                st.dataframe(paired[["method", "n", "mae", "rmse", "pivot_macro_mae"]], hide_index=True, width="stretch")
    expanded = data.get("expanded_residuals")
    if expanded:
        with st.expander(f"Resíduos ampliados · ANA {series_pivot}"):
            estimator = st.selectbox("Modelo de diagnóstico", ["harmonic", "rain"])
            paired = pd.DataFrame(expanded["rows"])
            rows = paired.loc[paired["pivot_id"].eq(series_pivot) & paired["model"].eq(estimator) & paired["target"].eq(target)]
            st.caption("Reavaliação de 2025. Limites ajustados com resíduos de 2024 fora do treino.")
            st.dataframe(rows[["month", "observed", "predicted", "residual", "lower", "upper", "status", "priority"]], hide_index=True, width="stretch")
            st.download_button("Baixar diagnóstico do pivô", rows.to_csv(index=False).encode("utf-8"),
                               file_name=f"aquaclima-residuos-ana-{series_pivot}.csv", mime="text/csv")
    with st.expander("Proveniência do Ciclo 03"):
        st.code(digest)
        st.text(model["protocol_sha256"])


def observatory_lab(target: str) -> None:
    package = PACKAGE / "cycle04"
    contract = "aqua4-lab-v1"
    manifest = json.loads((package / "manifest.json").read_bytes())

    def verified(name):
        contents = (package / name).read_bytes()
        if manifest["files"][name] != {"bytes": len(contents), "sha256": hashlib.sha256(contents).hexdigest()}:
            raise ValueError(f"Falha de integridade do Ciclo 04 em {name}")
        return contents

    def export(name, label):
        st.download_button(label, verified(name), file_name=f"aquaclima-ciclo04-{name}", mime="text/csv")

    data = json.loads(verified("summary.json"))
    if not (manifest["contract"] == data["contract"] == contract and manifest["history_sha256"] == data["history_sha256"]):
        raise ValueError("Manifesto do Ciclo 04 não corresponde aos resultados")
    views = ["Cobertura", "Modelos", "Anomalias", "Observatório 2026", "Centro orbital", "Sentinel-1"]
    if "regional" in data:
        views.append("Guadalupe")
    view = st.sidebar.selectbox("Área do Ciclo 04", views)
    if view == "Cobertura":
        st.subheader("Recuperação do histórico")
        before, after = data["coverage"]["cycle03"], data["coverage"]["cycle04"]
        st.caption(f'{data["recovery"]["new_positions"]} posições recuperadas em 2022. Sentinel-2 L2A, tile 23KKA, PB 05.10.')
        table = pd.DataFrame([{"ano": year, "potencial": row["potential"], "Ciclo 03": before["year"][year]["observed"],
                               "Ciclo 04": row["observed"], "pares pivô–cena": row["accepted_pivot_scene_pairs"]}
                              for year, row in after["year"].items()])
        st.dataframe(table, hide_index=True, width="stretch")
        with st.expander("Células CHIRPS"):
            st.dataframe(pd.DataFrame.from_dict(after["cells"], orient="index").drop(columns="states"), width="stretch")
        if st.checkbox("Explorar série histórica de um pivô"):
            series = pd.DataFrame(json.loads(verified("history.json")))
            pivot = st.selectbox("Pivô do histórico", sorted(series["pivot_id"].unique()))
            st.line_chart(series.loc[series["pivot_id"].eq(pivot)], x="month", y=target)
        export("history.csv", "Baixar histórico verificado")
    elif view == "Modelos":
        st.subheader("Contrastes em observações comuns")
        stage = st.selectbox("Edição experimental", ("development", "replay"),
                             format_func={"development": "Desenvolvimento 2022–2024", "replay": "Replay retrospectivo de 2025"}.get)
        edition = data["experiments"][stage]
        st.caption(edition["evaluation_scope"])
        protocol = st.selectbox("Protocolo", tuple(edition["files"]))
        model = json.loads(verified(edition["files"][protocol]))
        metrics = pd.DataFrame(model["metrics"]).loc[lambda df: df["target"].eq(target)]
        comparison = st.selectbox("Contraste", metrics["comparison"].unique())
        chosen = metrics.loc[metrics["comparison"].eq(comparison)]
        level = st.selectbox("Agregação", chosen["level"].unique())
        visible = chosen.loc[chosen["level"].eq(level)].drop(columns="paired_interval", errors="ignore")
        st.dataframe(visible, hide_index=True, width="stretch")
        observed = pd.DataFrame(model["predictions"]).loc[lambda df: df["scenario"].eq(protocol)
                   & df["comparison"].eq(comparison) & df["target"].eq(target)]
        if not observed.empty:
            pivot = st.selectbox("Pivô ANA", sorted(observed["pivot_id"].unique()))
            method = st.selectbox("Modelo da curva", chosen["method"].unique())
            picked = observed.loc[observed["pivot_id"].eq(pivot)].sort_values("month")
            st.line_chart(picked, x="month", y=["observed", method])
        st.download_button("Baixar métricas do contraste", visible.to_csv(index=False), file_name="aquaclima-ciclo04-contraste.csv", mime="text/csv")
    elif view == "Anomalias":
        st.subheader("Concordância e abstenção de resíduos")
        anomaly = data["anomalies"]
        st.caption(anomaly["comparison_scope"])
        st.dataframe(pd.DataFrame([{"edição": label, "pontuadas": anomaly[label]["model_evaluation_positions"],
                                   "comparáveis": anomaly[label]["residual_paired_positions"], **anomaly[label]["paired_flags"]}
                                  for label in ("cycle03", "cycle04")]), hide_index=True, width="stretch")
        rows = pd.DataFrame(json.loads(verified("anomalies.json"))).loc[lambda df: df["target"].eq(target)]
        pivot = st.selectbox("Pivô da investigação", sorted(rows["pivot_id"].unique()))
        st.dataframe(rows.loc[rows["pivot_id"].eq(pivot)], hide_index=True, width="stretch")
        st.caption(anomaly["priority"])
        export("anomalies.csv", "Baixar posições comparáveis e abstidas")
    elif view == "Observatório 2026":
        st.subheader("Observatório experimental de 2026")
        scope = data["observatory"]
        st.caption(f'Corte em {scope["cutoff"]}. Última observação aceita em {scope["last_observation"]}.')
        st.dataframe(pd.DataFrame(scope["coverage"]), hide_index=True, width="stretch")
        rows = pd.DataFrame(json.loads(verified("observatory.json")))
        pivot = st.selectbox("Pivô do observatório", sorted(rows["pivot_id"].unique()))
        series = rows.loc[rows["pivot_id"].eq(pivot)].copy()
        series[target] = series[target].where(series["observation_status"].eq("ok"))
        st.line_chart(series, x="month", y=[target, f"historical_{target}"])
        st.caption(scope["reference"])
        export("observatory.csv", "Baixar série e proveniência")
    elif view == "Centro orbital":
        case = data["orbital"]
        st.subheader(f'Comparação orbital · ANA {case["pivot_id"]}')
        st.caption(f'{case["comparable_area_ha"]:.2f} ha válidos nas duas datas. Observações Sentinel-2 L2A em grade de 20 m.')
        layer = st.selectbox("Camada", ("ndvi", "ndmi", "rgb", "false_colour"), format_func={"ndvi":"NDVI", "ndmi":"NDMI", "rgb":"RGB", "false_colour":"Falsa cor"}.get)
        assets = [row["asset"] for row in case["rgb"]] if layer == "rgb" else [case["products"][layer][name] for name in ("first", "second")]
        for column, asset, scene in zip(st.columns(2), assets, case["scenes"], strict=True):
            column.image(verified(f"orbital/{asset}"), caption=scene["date"], width="stretch")
        if layer in ("ndvi", "ndmi"):
            st.image(verified(f'orbital/{case["products"][layer]["difference"]}'), caption="Data final menos inicial. Escala −0,4 a 0,4.", width=240)
            st.dataframe(pd.DataFrame([row["percentiles"] for row in case["indices"][layer]["common_dates"]]), hide_index=True, width="stretch")
    elif view == "Sentinel-1":
        st.subheader("Radar Sentinel-1 RTC")
        st.caption(data["radar"]["scope"])
        rows = pd.DataFrame(json.loads(verified("radar.json")))
        pivot = st.selectbox("Pivô do piloto radar", sorted(rows["pivot_id"].unique()))
        st.dataframe(rows.loc[rows["pivot_id"].eq(pivot)], hide_index=True, width="stretch")
        export("radar.csv", "Baixar pares multissensor")
    else:
        regional = data["regional"]
        st.subheader("Transferência regional · Guadalupe")
        st.caption(regional["scope"])
        st.dataframe(pd.DataFrame(regional["metrics"]).loc[lambda df: df["target"].eq(target)].drop(columns="paired_interval"), width="stretch")
        export("regional.csv", "Baixar avaliação de Guadalupe")


def main() -> None:
    st.set_page_config(page_title="AquaClima · Pesquisa local", layout="wide")
    st.title("AquaClima · Pesquisa local")
    try:
        data, digest = read_package()
    except (OSError, ValueError, KeyError) as error:
        st.error(str(error))
        st.stop()
    st.caption("Exploração das saídas científicas reproduzidas. O WebGIS é a interface principal de investigação.")
    studies = list(PERIODS)
    if (PACKAGE / "cycle03-manifest.json").is_file():
        studies.append("Desenvolvimento · Ciclo 03")
    if (PACKAGE / "cycle04/manifest.json").is_file():
        studies.append("Observatório e experimentos · Ciclo 04")
    period = st.sidebar.selectbox("Conjunto", studies, index=1)
    visible = st.sidebar.selectbox("Índice", list(TARGETS))
    target = TARGETS[visible]
    if period == "Desenvolvimento · Ciclo 03":
        research(target)
        return
    if period == "Observatório e experimentos · Ciclo 04":
        try:
            observatory_lab(target)
        except (OSError, ValueError, KeyError) as error:
            st.error(str(error))
        return
    mode = PERIODS[period]
    expanded = data.get("expanded_2025")
    size = "30" if mode == "common" else "10"
    if mode == "monthly_2025" and expanded:
        size = st.sidebar.selectbox("Coorte", [n for n in ("10", "20", "30") if int(n) <= expanded["size"]])
    options = data["cohorts"][size]
    if mode == "experimental_2026":
        options = options[:5]
    pivot_id = st.sidebar.selectbox("Pivô ANA", options)
    raw = data[mode] if mode == "monthly_2025" else data[mode]["rows"]
    table = pd.DataFrame(raw)
    if mode == "monthly_2025" and expanded and size != "10":
        table = pd.concat([table, pd.DataFrame(expanded["rows"])], ignore_index=True)
        table = table.loc[table["pivot_id"].isin(options)]
    selected = table.loc[table["pivot_id"].eq(pivot_id)].copy()
    if mode == "common":
        st.subheader("Comparação territorial")
        st.write(f'{len(table)} observações aceitas na cena {data["common"]["scene"]["scene_id"]}.')
        st.dataframe(table[["pivot_id", "valid_pixel_pct", "ndvi_median", "ndmi_median", "savi_median"]], width="stretch", hide_index=True)
    else:
        explore, models, residuals = st.tabs(["Série e cobertura", "Modelos", "Resíduos de 2025"])
        with explore:
            st.subheader(f"Série mensal do pivô {pivot_id}")
            accepted = int(selected["monthly_status"].eq("ok").sum())
            st.metric("Meses com observação", f"{accepted}/{len(selected)}")
            st.line_chart(selected, x="month", y=target)
            st.dataframe(selected[["month", "acquisition_stage", target, "n_accepted_scenes", "valid_pixel_pct_min"]], width="stretch", hide_index=True)
        with models:
            evaluation = data[mode].get("models", {}) if mode == "experimental_2026" else data["models"]
            st.subheader("Desempenho em meses comuns")
            metrics = pd.DataFrame(evaluation.get("macro", []))
            scope = "all_calendar_months"
            if not metrics.empty:
                scope = st.selectbox("Escopo", list(metrics["scope"].unique()))
                comparable = metrics.loc[metrics["scope"].eq(scope) & metrics["target"].eq(target)]
                st.dataframe(comparable[["comparison", "method", "eligible_pivots", "scored_pivot_months", "macro_mae", "macro_rmse"]],
                             width="stretch", hide_index=True)
            predictions = pd.DataFrame(evaluation.get("predictions", []))
            if not predictions.empty:
                predictions = predictions.loc[predictions["pivot_id"].eq(pivot_id) & predictions["target"].eq(target)]
            if predictions.empty:
                st.info("Predições individuais disponíveis para os cinco pivôs históricos.")
            else:
                method = st.selectbox("Método", list(predictions["method"].unique()))
                st.line_chart(predictions.loc[predictions["method"].eq(method)], x="month", y=["observed", "predicted"])
            if mode == "monthly_2025" and data.get("sensitivity"):
                with st.expander("Temperatura e transferência entre pivôs"):
                    for title, key in (("Temperatura antecedente", "temperature"), ("Transferência territorial", "transfer")):
                        st.markdown(f"**{title}**")
                        rows = pd.DataFrame(data["sensitivity"][key]["macro"])
                        rows = rows.loc[rows["scope"].eq(scope) & rows["target"].eq(target)]
                        st.dataframe(rows[["method", "scored_pivot_months", "macro_mae", "macro_rmse"]], width="stretch", hide_index=True)
        with residuals:
            st.subheader("Desvios experimentais")
            diagnostics = pd.DataFrame(data["residuals"]["rows"])
            rows = diagnostics.loc[diagnostics["pivot_id"].eq(pivot_id) & diagnostics["target"].eq(target)]
            st.caption("Limiares calibrados com resíduos de 2024. A confirmação agronômica requer evidência independente.")
            if rows.empty:
                st.info("O pivô selecionado está fora do experimento de calibração.")
            else:
                st.dataframe(rows[["month", "residual", "lower", "upper", "valid_pixel_pct_min", "diagnostic_status", "review_priority"]],
                             width="stretch", hide_index=True)
    st.download_button("Baixar tabela do pivô", selected.to_csv(index=False).encode("utf-8"),
                       file_name=f"aquaclima-{mode}-{pivot_id}.csv", mime="text/csv")
    with st.expander("Proveniência do pacote"):
        st.code(digest)
        st.json(data["source_hashes"], expanded=False)


main()

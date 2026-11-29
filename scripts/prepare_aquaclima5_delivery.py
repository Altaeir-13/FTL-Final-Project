"""Build the independently verified final Cycle 05 package."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from prepare_aquaclima2_delivery import LAUNCHER, SERVER_CYCLE04
from verify_aquaclima5_bundle import check, digest


PREFIX = "offline/FTL-Final-Project/"
OUTPUT = Path("entrega/aquaclima-2-ciclo05")
BUILD = Path("build/cycle05")


def make(receipt: Path | None, staging: bool) -> None:
    files = {}

    def add(name, source):
        if name in files or source.is_symlink():
            raise ValueError(f"Entrada duplicada ou link simbólico em {name}")
        files[name] = source.read_bytes()

    def tree(prefix, root):
        for source in sorted(root.rglob("*")):
            if source.is_file() and "__pycache__" not in source.parts:
                add(prefix + source.relative_to(root).as_posix(), source)

    add("LEIA-ME.md", OUTPUT / "LEIA-ME.md")
    tree(PREFIX,Path("web/dist"))
    tree("docs/ciclo05/",Path("docs/ciclo05"))
    add("docs/aquaclima-2-ciclo-05-auditoria.md",Path("docs/aquaclima-2-ciclo-05-auditoria.md"))
    for name in ("relatorio-cientifico.docx", "relatorio-cientifico.pdf", "apresentacao-ftl.pptx", "apresentacao-ftl.pdf"):
        add(f"materiais/{name}", BUILD / "materiais" / name)
    for name in ("ficha-guadalupe.pdf", "ficha-ana-8087.pdf", "ficha-ana-12957.pdf", "ficha-orbital-ana-8087.pdf"):
        add(f"materiais/{name}", BUILD / "auditoria/depois" / name)
    for stage in ("antes", "depois"):
        root = BUILD / "auditoria" / stage
        metadata = json.loads((root / "auditoria.json").read_bytes())
        metadata["artifact"].pop("directory",None)
        files[f"auditoria/{stage}/auditoria.json"] = (json.dumps(metadata,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
        for item in metadata["captures"]:
            add(f'auditoria/{stage}/{item["filename"]}',root/item["filename"])
    add("auditoria/desempenho-pareado.json", BUILD / "desempenho-pareado.json")
    project = ("pyproject.toml", "uv.lock", "LICENSE", "README.md", "scripts/streamlit_aquaclima2.py",
               "scripts/reproduce_aquaclima4_science.ps1", "scripts/prepare_aquaclima5_views.py", "scripts/render_aquaclima4_orbital.py",
               "scripts/record_aquaclima4_cycle.py", "scripts/export_aquaclima4_lab.py", "scripts/recover_aquaclima4_2022.py",
               "scripts/run_aquaclima2_groups.py", "scripts/pilot_aquaclima4_sentinel1.py", "scripts/snapshot_aquaclima4_observatory.py")
    for source in [*(Path(name) for name in project),*Path("configs").glob("*.json"),*Path("configs").glob("*.toml")]:
        add(f"science/{source.as_posix()}",source)
    tree("science/src/aquaclima/",Path("src/aquaclima"))
    evidence = Path("docs/evidencias/aquaclima-2")
    for name in ("referencia-prospectiva-2026-12.json", "estimativas-prospectivas-2026-12.csv"):
        add(f"science/emissao-prospectiva/{name}",evidence / "ciclo03" / name)
    for name in ("anomalies.json","guadalupe.json","observatory.json","orbital.json","radar.json","coverage-sources-and-gaps.json",
                 "validation-development.json","validation-replay.json","paired-before-after.json","radiometric-impact.json"):
        add(f"science/evidencias-ciclo04/{name}",evidence / "ciclo04" / name)
    add("VERIFICAR.py",Path("scripts/verify_aquaclima5_bundle.py"))
    files["offline/INICIAR.cmd"] = LAUNCHER.replace("\n", "\r\n").encode("ascii")
    server = SERVER_CYCLE04.replace("from functools", "from os import environ\nfrom functools").replace(
        'with OfflineServer(("127.0.0.1", 4173), handler) as server:',
        'port = int(environ.get("AQUACLIMA_OFFLINE_PORT", "4173"))\nwith OfflineServer(("127.0.0.1", port), handler) as server:').replace(
        'print("AquaClima 2.0 · http://127.0.0.1:4173/FTL-Final-Project/#laboratorio", flush=True)',
        'print(f"AquaClima 2.0 · http://127.0.0.1:{server.server_port}/FTL-Final-Project/", flush=True)')
    files["offline/servir.py"] = server.encode("utf-8")
    webgis = "\n".join(f"{name.removeprefix(PREFIX)}\0{digest(files[name])}" for name in sorted(files) if name.startswith(PREFIX))
    artifact = digest(webgis.encode("utf-8"))
    audit = json.loads(files["auditoria/depois/auditoria.json"])
    if artifact != audit["artifact"]["artifact_sha256"]:
        raise ValueError("As capturas finais devem corresponder ao build atual")
    manifest = {"candidata": "2.0.0-ciclo05", "webgis_commit": audit["revision"], "webgis_sha256":artifact,
                "edicao_cientifica_sha256":digest(files[PREFIX+"lab/cycle04/manifest.json"]),
                "apresentacao_sha256":digest(files[PREFIX+"lab/cycle05/manifest.json"]),
                "referencias": {"ciclo04":"ea5ec28", "entrada_ciclo05":"2a63130", "publica":"1.1.0"},
                "recibo_navegador_incluido": receipt is not None}
    if receipt:
        evidence_result = json.loads(receipt.read_bytes())
        edge = evidence_result["edge"]
        orbit = evidence_result["orbital"]
        if (evidence_result["webgis_sha256"] != artifact or edge["passed"] != edge["total"] or not edge["total"]
                or any(edge[key] for key in ("failed", "flaky", "skipped")) or orbit["coldContexts"] < 8
                or orbit["layerChecks"] != 4*orbit["coldContexts"] or orbit["external"] or orbit["errors"]):
            raise ValueError("O recibo de navegador deve aprovar o mesmo WebGIS")
        add("RECIBO-OFFLINE.json", receipt)
    files["MANIFESTO.json"] = (json.dumps(manifest,indent=2,ensure_ascii=False)+"\n").encode("utf-8")
    files["SHA256SUMS.txt"] = "".join(f"{digest(content)}  {name}\n" for name,content in sorted(files.items())).encode("utf-8")
    target = BUILD / "candidata-homologacao.zip" if staging else OUTPUT.with_suffix(".zip")
    temporary = target.with_suffix(".zip.part")
    try:
        with ZipFile(temporary,"w",compression=ZIP_DEFLATED,compresslevel=9) as archive:
            for name, content in sorted(files.items()):
                info = ZipInfo(name,date_time=(2026,11,28,0,0,0))
                archive.writestr(info,content,compress_type=ZIP_DEFLATED,compresslevel=9)
        verification = check(temporary)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    target.with_suffix(".sha256").write_text(f'{verification["zip_sha256"]}  {target.name}\n',encoding="ascii",newline="\n")
    target.with_name(target.stem+"-verificacao.json").write_text(json.dumps(verification,indent=2)+"\n",encoding="utf-8")
    print(f"{target}: {verification['arquivos']} arquivos conferidos e {target.stat().st_size} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--recibo-offline",type=Path)
    mode.add_argument("--staging",action="store_true")
    args = parser.parse_args()
    make(args.recibo_offline,args.staging)

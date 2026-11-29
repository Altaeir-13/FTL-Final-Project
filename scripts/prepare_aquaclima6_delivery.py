"""Build a versioned complement without changing the approved Cycle 05 ZIP."""

import argparse
import json
from pathlib import Path
import re

from verify_aquaclima6_release import (
    BASE_PREFIX,
    PATCH_PREFIX,
    digest,
    inventory,
    pages_hash,
    read_files,
    verify_base,
    verify_pages,
    write_zip,
)


BUILD = Path("build/cycle06")
RECEIPT_BASE = Path("entrega/aquaclima-2-ciclo05-verificacao.json")
BASE = Path("entrega/aquaclima-2-ciclo05.zip")
RELEASE_DIR = Path("entrega/aquaclima-2-ciclo06")
RELEASE_NAME = "aquaclima-2-ciclo06-complemento"


def serialized(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def prepare(source_commit, public_commit, receipt):
    base = verify_base(BASE)
    known = json.loads(RECEIPT_BASE.read_bytes())
    if base["arquivos"] != 284 or any(known[key] != value for key, value in base.items()):
        raise ValueError("O ZIP de base diverge da candidata homologada")
    old = {name.removeprefix(BASE_PREFIX): content for name, content in read_files(BASE).items() if name.startswith(BASE_PREFIX)}
    pages = read_files(Path("web/dist"))
    stable = ("data/", "regions/", "lab/")
    if ({name: content for name, content in old.items() if name.startswith(stable)} !=
            {name: content for name, content in pages.items() if name.startswith(stable)}):
        raise ValueError("O acervo científico ou seus derivados divergiram do Ciclo 05")
    approved = pages_hash(pages)
    if receipt:
        result = json.loads(receipt.read_bytes())
        if result["offline"]["webgis_sha256"] != approved or result["offline"]["edge"]["passed"] != result["offline"]["edge"]["total"]:
            raise ValueError("O recibo deve registrar o build aprovado em Edge")

    pages_zip = BUILD / "aquaclima-2.0.0-pages.zip"
    if not pages_zip.is_file():
        write_zip(pages_zip, pages)
    verify_pages(read_files(pages_zip), approved)
    rollback = BUILD / "aquaclima-1.1.0-pages-rollback.zip"
    rollback_receipt = BUILD / "rollback-1.1.0.json"
    preserved = json.loads(rollback_receipt.read_bytes())
    verify_pages(read_files(rollback), preserved["artifact_sha256"])
    if digest(rollback.read_bytes()) != preserved["zip_sha256"]:
        raise ValueError("O ZIP de rollback diverge do recibo da 1.1.0")

    patch = {f"{PATCH_PREFIX}{name}": content for name, content in pages.items() if old.get(name) != content}
    manifests = ("data/manifest.json", "regions/catalog.json", "lab/manifest.json", "lab/cycle03-manifest.json",
                 "lab/cycle04/manifest.json", "lab/cycle05/manifest.json")
    manifest = {"candidata": "2.0.0-ciclo06", "versao_planejada": "2.0.0", "commit_fontes": source_commit,
                "commit_publico_preparado": public_commit, "base": base, "edicao_cientifica": "aqua4-lab-v1",
                "inventarios": {name: digest(pages[name]) for name in manifests if name in pages},
                "webgis": {"sha256": approved, "zip_sha256": digest(pages_zip.read_bytes()), "zip_bytes": pages_zip.stat().st_size,
                           "arquivos": len(pages), "bytes": sum(map(len, pages.values())), "remover": sorted(old.keys() - pages.keys())},
                "rollback": preserved}
    files = {"MANIFESTO.json": serialized(manifest), **patch}
    files["LEIA-ME.md"] = (RELEASE_DIR / "LEIA-ME.md").read_bytes()
    files["VERIFICAR.py"] = Path("scripts/verify_aquaclima6_release.py").read_bytes()
    files["verify_aquaclima5_bundle.py"] = Path("scripts/verify_aquaclima5_bundle.py").read_bytes()
    files["rollback/" + rollback.name] = rollback.read_bytes()
    files["rollback/" + rollback_receipt.name] = rollback_receipt.read_bytes()
    if receipt:
        files["RECIBO.json"] = receipt.read_bytes()
    for file in Path("docs/ciclo06").glob("*.md"):
        if file.name == "relatorio.md":
            continue
        content = file.read_bytes()
        if file.name == "matriz-de-aderencia.md":
            content = content.replace(b"(relatorio.md)", b"(../materiais/relatorio-cientifico.pdf)")
        files["docs/" + file.name] = content
    for name in ("relatorio-cientifico.pdf", "relatorio-cientifico.docx", "apresentacao-ftl.pptx", "apresentacao-ftl.pdf"):
        files["materiais/" + name] = (BUILD / "materiais" / name).read_bytes()
    capture = BUILD / "auditoria/depois"
    for name in ("ficha-orbital-ana-8087.pdf", "ficha-orbital-ana-8087.html", "ficha-ana-8087.pdf", "ficha-ana-12957.pdf", "ficha-guadalupe.pdf"):
        files["materiais/" + name] = (capture / name).read_bytes()
    for name in ("ficha-orbital-complementar.jpg", "investigacao-integrada.jpg", "observatorio-guadalupe.jpg"):
        files["evidencias/" + name] = (capture / name).read_bytes()
    for name in ("arvore-publica.json", "arvore-publica.sha256"):
        files["evidencias/" + name] = (BUILD / name).read_bytes()
    files["evidencias/inventario-pages.sha256"] = inventory(pages)
    files["SHA256SUMS.txt"] = inventory(files)

    target = RELEASE_DIR.with_name(RELEASE_NAME + ".zip") if receipt else BUILD / (RELEASE_NAME + "-qa.zip")
    write_zip(target, files)
    checksum = digest(target.read_bytes())
    if receipt:
        target.with_suffix(".sha256").write_text(f"{checksum}  {target.name}\n", encoding="ascii", newline="\n")
    print(json.dumps({"pacote": target.name, "sha256": checksum, "bytes": target.stat().st_size,
                      "arquivos": len(files), "artefato": manifest["webgis"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fontes", required=True)
    parser.add_argument("--publico", required=True)
    parser.add_argument("--recibo", type=Path)
    args = parser.parse_args()
    if any(not re.fullmatch(r"[0-9a-f]{40}", value) for value in (args.fontes, args.publico)):
        parser.error("Os dois commits requerem o SHA-1 completo")
    prepare(args.fontes, args.publico, args.recibo)

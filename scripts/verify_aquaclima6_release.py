"""Conferir e montar o complemento do AquaClima ou verificar os bytes do GitHub Pages."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path, PurePosixPath
import re
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from verify_aquaclima5_bundle import check as verify_base, digest


BASE_PREFIX = "offline/FTL-Final-Project/"
PATCH_PREFIX = "patch/webgis/"
PUBLIC_URL = "https://altaeir-13.github.io/FTL-Final-Project/"


def read_files(path):
    if path.is_dir():
        entries = list(path.rglob("*"))
        if any(entry.is_symlink() for entry in entries):
            raise ValueError("O inventário tem um link simbólico")
        return {entry.relative_to(path).as_posix(): entry.read_bytes() for entry in entries if entry.is_file()}
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or archive.testzip() is not None:
            raise ValueError("O ZIP tem nomes duplicados ou falha de CRC")
        for name in names:
            entry = PurePosixPath(name)
            if entry.is_absolute() or ".." in entry.parts or "\\" in name or ":" in name or name != entry.as_posix():
                raise ValueError("O ZIP tem um caminho inválido")
        return {name: archive.read(name) for name in names}


def write_zip(destination, files):
    with ZipFile(destination, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, content in sorted(files.items()):
            info = ZipInfo(name, date_time=(2026, 11, 28, 0, 0, 0))
            archive.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)


def inventory(files):
    return "".join(f"{digest(content)}  {name}\n" for name, content in sorted(files.items())).encode("utf-8")


def pages_hash(files):
    return digest("\n".join(f"{name}\0{digest(content)}" for name, content in sorted(files.items())).encode("utf-8"))


def verify_pages(files, expected):
    if files.get(".nojekyll") != b"" or "index.html" not in files:
        raise ValueError("Faltam as entradas do GitHub Pages")
    actual = pages_hash(files)
    if not re.fullmatch(r"[0-9a-f]{64}", expected) or actual != expected:
        raise ValueError(f"SHA-256 do WebGIS divergente: {actual}")
    return {"arquivos_pages": len(files), "webgis_sha256": actual}


def compare_public(files):
    def compare(item):
        name, expected = item
        url = PUBLIC_URL + quote(name, safe="/")
        request = Request(url, headers={"User-Agent": "AquaClima-verificacao", "Cache-Control": "no-cache"})
        try:
            with urlopen(request, timeout=30) as response:
                if response.status != 200 or response.geturl() != url or response.read() != expected:
                    raise ValueError(f"Bytes publicados divergentes em {name}")
                return response.status
        except HTTPError as error:
            if name != ".nojekyll" or error.code != 404:
                raise
            return error.code

    with ThreadPoolExecutor(max_workers=5) as pool:
        statuses = dict(zip(files, pool.map(compare, files.items()), strict=True))
    compare(("", files["index.html"]))
    return {"url": PUBLIC_URL, "arquivos_runtime_igualmente_servidos": len(statuses) - 1,
            "index_raiz_identico": True, "nojekyll_http": statuses[".nojekyll"]}


def read_complement(path):
    files = read_files(path)
    recorded = files.pop("SHA256SUMS.txt")
    if inventory(files) != recorded:
        raise ValueError("Inventário SHA-256 divergente no complemento")
    manifest = json.loads(files["MANIFESTO.json"])
    if manifest["candidata"] != "2.0.0-ciclo06":
        raise ValueError("Edição do complemento divergente")
    return files, manifest


def assemble(base, complement, destination, pages_zip):
    files, manifest = read_complement(complement)
    base_receipt = verify_base(base)
    if any(base_receipt[key] != value for key, value in manifest["base"].items()):
        raise ValueError("Use o ZIP homologado do Ciclo 05 identificado no manifesto")
    previous = read_files(base)
    pages = {name.removeprefix(BASE_PREFIX): content for name, content in previous.items() if name.startswith(BASE_PREFIX)}
    for name in manifest["webgis"]["remover"]:
        del pages[name]
    pages.update({name.removeprefix(PATCH_PREFIX): content for name, content in files.items() if name.startswith(PATCH_PREFIX)})
    result = verify_pages(pages, manifest["webgis"]["sha256"])
    for name, value in manifest["inventarios"].items():
        if digest(pages[name]) != value:
            raise ValueError(f"Inventário científico divergente: {name}")

    destination.mkdir(parents=True)
    offline = {name: content for name, content in previous.items() if name.startswith("science/") or
               name in ("offline/INICIAR.cmd", "offline/servir.py", "docs/ciclo05/resumo-executivo.md", "docs/ciclo05/reproducao.md")}
    offline.update({f"{BASE_PREFIX}{name}": content for name, content in pages.items()})
    offline.update({name: content for name, content in files.items() if not name.startswith((PATCH_PREFIX, "rollback/"))})
    for name, content in offline.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    if pages_zip:
        write_zip(pages_zip, pages)
        result["pages_zip_sha256"] = digest(pages_zip.read_bytes())
        if result["pages_zip_sha256"] != manifest["webgis"]["zip_sha256"]:
            raise ValueError("ZIP do Pages divergente")
    return result | {"candidata": manifest["candidata"], "commit_fontes": manifest["commit_fontes"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pages = commands.add_parser("pages", help="Verificar um build estático, ZIP ou diretório")
    pages.add_argument("artefato", type=Path)
    pages.add_argument("sha256")
    pages.add_argument("--publico", action="store_true", help="Conferir os bytes do Pages, sem servidor local")
    mount = commands.add_parser("montar", help="Verificar os dois ZIPs e montar a candidata para demonstração")
    mount.add_argument("base", type=Path)
    mount.add_argument("complemento", type=Path)
    mount.add_argument("saida", type=Path)
    mount.add_argument("--pages-zip", type=Path)
    args = parser.parse_args()
    if args.command == "pages":
        files = read_files(args.artefato)
        result = verify_pages(files, args.sha256)
        if args.publico:
            result.update(compare_public(files))
    else:
        result = assemble(args.base, args.complemento, args.saida, args.pages_zip)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

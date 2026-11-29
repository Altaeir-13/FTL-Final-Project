"""Verify an AquaClima Cycle 05 ZIP or its extracted directory with Python only."""

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def verify(names, read):
    if len(set(names)) != len(names):
        raise ValueError("O inventário contém caminhos duplicados")
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name or name != path.as_posix():
            raise ValueError("O inventário contém um caminho inválido")
    expected = {}
    for line in read("SHA256SUMS.txt").decode("utf-8").splitlines():
        sha, name = line.split("  ", 1)
        if name in expected or not re.fullmatch(r"[a-f0-9]{64}", sha):
            raise ValueError("Entrada SHA-256 duplicada ou inválida")
        expected[name] = sha
    if set(expected) != set(names) - {"SHA256SUMS.txt"}:
        raise ValueError("Arquivos ausentes ou fora do inventário")
    for name, sha in expected.items():
        if digest(read(name)) != sha:
            raise ValueError(f"SHA-256 divergente em {name}")
    manifest = json.loads(read("MANIFESTO.json"))
    prefix = "offline/FTL-Final-Project/"
    artifact = sorted(f"{key.removeprefix(prefix)}\0{value}" for key, value in expected.items() if key.startswith(prefix))
    if digest("\n".join(artifact).encode("utf-8")) != manifest["webgis_sha256"]:
        raise ValueError("Identidade do WebGIS divergente")
    base = prefix + "lab/"
    if expected[base+"cycle04/manifest.json"] != manifest["edicao_cientifica_sha256"] or expected[base+"cycle05/manifest.json"] != manifest["apresentacao_sha256"]:
        raise ValueError("Identidade do acervo divergente")
    return {"arquivos": len(names), "webgis_sha256": manifest["webgis_sha256"], "inventario_sha256": digest(read("SHA256SUMS.txt"))}


def check(path):
    if path.is_dir():
        entries = list(path.rglob("*"))
        if any(file.is_symlink() for file in entries):
            raise ValueError("Link simbólico encontrado na extração")
        files = [file.relative_to(path).as_posix() for file in entries if file.is_file()]
        return verify(files, lambda name: (path / name).read_bytes())
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Falha de CRC no ZIP")
        return verify(archive.namelist(), archive.read) | {"zip_sha256": digest(path.read_bytes())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pacote", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    print(json.dumps(check(parser.parse_args().pacote), indent=2, ensure_ascii=False))

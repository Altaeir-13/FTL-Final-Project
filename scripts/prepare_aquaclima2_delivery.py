"""Assemble and verify the local AquaClima 2.0 offline delivery archive."""

import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from aquaclima.storage.http import checksum, write_atomic


BASE_DELIVERY = Path("entrega/aquaclima-2-ciclo01")
DOCS = Path("docs")
ROOT = Path("web/dist")
EXPECTED = ("relatorio-aquaclima-2.pdf", "aquaclima-2-ftl.pptx", "aquaclima-2-ftl.pdf",
            "aquaclima-2-climate-tech.pptx", "aquaclima-2-climate-tech.pdf")
SOURCES = ("relatorio-cientifico-aquaclima-2.md", "aquaclima-2-apresentacao.md", "aquaclima-2-fichas.md",
           "aquaclima-2-produto.md", "aquaclima-2-ciclo-01.md", "aquaclima-2-execucao.md", "aquaclima-2-clima.md",
           "aquaclima-2-cobertura.md", "aquaclima-2-territorio.md")
HISTORICAL = "https://github.com/Altaeir-13/FTL-Final-Project/blob/d899f76f3a652a5e4f4e683ecc847e63a0e47ca4/"
LAUNCHER = '''@echo off
where py >nul 2>&1
if errorlevel 1 goto python
py -3 "%~dp0servir.py"
goto fim
:python
python "%~dp0servir.py"
:fim
pause
'''
SERVER = '''"""Serve the offline bundle at the same project base as the tested build."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

directory = str(Path(__file__).resolve().parent)
handler = partial(SimpleHTTPRequestHandler, directory=directory)
with ThreadingHTTPServer(("127.0.0.1", 4173), handler) as server:
    print("AquaClima 2.0 · http://127.0.0.1:4173/FTL-Final-Project/#laboratorio", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
'''
SERVER_CYCLE04 = '''"""Serve the offline edition on loopback, with persistent browser connections."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class OfflineHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"


class OfflineServer(ThreadingHTTPServer):
    request_queue_size = 64


directory = str(Path(__file__).resolve().parent)
handler = partial(OfflineHandler, directory=directory)
with OfflineServer(("127.0.0.1", 4173), handler) as server:
    print("AquaClima 2.0 · http://127.0.0.1:4173/FTL-Final-Project/#laboratorio", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
'''


def portable_links(doc: Path, members: set[str]) -> bytes:
    def rewrite(match: re.Match) -> str:
        value = match[1]
        url = urlsplit(value)
        if url.scheme or not url.path:
            return match[0]
        local = (doc.parent / url.path).resolve().relative_to(Path.cwd()).as_posix()
        if local in members or any(name.startswith(local.rstrip("/") + "/") for name in members):
            return match[0]
        if not Path(local).is_file():
            raise ValueError(f"Referência ausente no pacote de entrega: {value}")
        suffix = f"#{url.fragment}" if url.fragment else ""
        return f"]({HISTORICAL}{quote(local, safe='/')}{suffix})"

    return re.sub(r"\]\(([^)\s]+)\)", rewrite, doc.read_text(encoding="utf-8")).encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle", type=int, choices=(1, 2, 3, 4), default=1)
    args = parser.parse_args()
    delivery = Path(f"entrega/aquaclima-2-ciclo{args.cycle:02d}")
    output = delivery.with_suffix(".zip")
    if not (ROOT / "lab/manifest.json").is_file() or not all((BASE_DELIVERY / item).is_file() for item in EXPECTED):
        raise FileNotFoundError("Compile e verifique o WebGIS e os cinco documentos antes de empacotar")
    laboratory = json.loads((ROOT / "lab/data.json").read_bytes())
    if (bool(laboratory.get("sensitivity")) != (args.cycle >= 2)
            or (ROOT / "lab/cycle03-manifest.json").is_file() != (args.cycle >= 3)
            or (ROOT / "lab/cycle04/manifest.json").is_file() != (args.cycle == 4)):
        raise ValueError("A edição do WebGIS compilado diverge do ciclo solicitado")
    files = {name: (BASE_DELIVERY / name).read_bytes() for name in EXPECTED}
    sources = SOURCES
    if args.cycle >= 2:
        sources += ("aquaclima-2-ciclo-02.md", "aquaclima-2-adendo.md")
        files["adendo-cientifico.pdf"] = (Path("entrega/aquaclima-2-ciclo02") / "adendo-cientifico.pdf").read_bytes()
    if args.cycle >= 3:
        sources += ("aquaclima-2-ciclo-03.md", "aquaclima-2-adendo-ciclo-03.md", "aquaclima-2-ciclo-03-demo.md")
        for name in ("adendo-ciclo-03.pdf", "aquaclima-ciclo-03.pptx", "aquaclima-ciclo-03.pdf"):
            files[name] = (Path("entrega/aquaclima-2-ciclo03") / name).read_bytes()
    if args.cycle == 4:
        sources += ("aquaclima-2-ciclo-04.md", "aquaclima-2-adendo-ciclo-04.md", "aquaclima-2-ciclo-04-demo.md", "aquaclima-2-ciclo-04-fontes.md")
        for name in ("relatorio-ciclo-04.pdf", "aquaclima-ciclo-04.pptx", "aquaclima-ciclo-04.pdf"):
            files[name] = (delivery / name).read_bytes()
        for name in ("development-lab-v1", "cycle04-validation-v1", "elastic-net-development-v1", "expanded-residual-v1",
                     "prospective-baseline-v1", "temporal-replay-2025-v1", "temperature-v1"):
            source = Path(f"configs/aquaclima-2-{name}.json")
            files[source.as_posix()] = source.read_bytes()
        ingest = ("audit_aquaclima3_pc.py", "recover_aquaclima4_2022.py", "run_aquaclima2_groups.py", "pilot_aquaclima4_sentinel1.py",
                  "render_aquaclima4_orbital.py", "snapshot_aquaclima4_observatory.py", "reproduce_aquaclima4_science.ps1",
                  "export_aquaclima4_lab.py", "record_aquaclima4_cycle.py", "streamlit_aquaclima2.py")
        project = [Path(name) for name in ("pyproject.toml", "uv.lock", "README.md", "LICENSE")]
        project += [Path("scripts") / name for name in ingest]
        project += sorted(Path("src/aquaclima").rglob("*.py"))
        project += sorted(file for file in Path("configs").iterdir() if file.suffix in (".json", ".toml"))
        for source in project:
            if source.is_symlink():
                raise ValueError(f"Link simbólico inesperado no código: {source}")
            files[f"science/{source.as_posix()}"] = source.read_bytes()
    for folder in (Path("docs/evidencias/aquaclima-2"), ROOT):
        prefix = "offline/FTL-Final-Project" if folder == ROOT else folder.as_posix()
        for path in folder.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"Link simbólico inesperado em {folder}")
            if path.is_file():
                files[f"{prefix}/{path.relative_to(folder).as_posix()}"] = path.read_bytes()
    files["offline/INICIAR.cmd"] = LAUNCHER.replace("\n", "\r\n").encode("ascii")
    files["offline/servir.py"] = (SERVER_CYCLE04 if args.cycle == 4 else SERVER).encode("utf-8")
    files["LEIA-ME.md"] = (delivery / "LEIA-ME.md").read_bytes()
    members = set(files) | {f"docs/{name}" for name in sources}
    files.update({f"docs/{name}": portable_links(DOCS / name, members) for name in sources})
    expected = {name: sha256(payload).hexdigest() for name, payload in files.items()}
    sums = "".join(f"{digest}  {name}\n" for name, digest in sorted(expected.items())).encode("utf-8")
    files["SHA256SUMS.txt"] = sums
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".zip.part")
    try:
        with ZipFile(temporary, mode="w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for name, content in sorted(files.items()):
                info = ZipInfo(name, date_time=(2026, 11, 28 if args.cycle == 4 else 27, 0, 0, 0))
                archive.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None or set(archive.namelist()) != set(files) or any(archive.read(k) != v for k, v in files.items()):
                raise ValueError("Os arquivos internos do pacote divergem do inventário")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    write_atomic(output.with_suffix(".sha256"), f"{checksum(output)}  {output.name}\n".encode("ascii"))
    print(f"{output}: {len(files)} arquivos verificados, {output.stat().st_size} bytes")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build a pinned LRime ZIP suitable for importing as a separate Rime directory."""
import argparse
import concurrent.futures
import io
from pathlib import Path
import shutil
import tarfile
import urllib.request
import zipfile

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "polyglot"
VERSION = "1.0.0-beta.1"
UPSTREAM = {
    "rime-luna-pinyin": ("84685a7e7793e43278ca29368977b79d74d37a03", ("luna_pinyin.dict.yaml",)),
    "rime-terra-pinyin": ("723e51bc266cf9464530c1ddedb856aa18e3da34", ("terra_pinyin.dict.yaml",)),
    "rime-stroke": ("1e8fff9b9494ddec23b0cbc526bcfd8171a6fd48", ("stroke.dict.yaml", "stroke.schema.yaml")),
    "rime-essay": ("d95eeae056df429ecf993038c325a216f0b28c5b", ("essay.txt",)),
    "rime-prelude": ("cdda3e9a58eb8e980004c69daecd7692df48c02b", ("key_bindings.yaml", "punctuation.yaml", "symbols.yaml")),
    "rime-cantonese": ("259f0e48bba840c3a2e0d117539e96937f3d89bc", (
        "jyut6ping3.dict.yaml", "jyut6ping3.chars.dict.yaml", "jyut6ping3.words.dict.yaml",
        "jyut6ping3.phrase.dict.yaml", "jyut6ping3.lettered.dict.yaml",
        "jyut6ping3.maps.dict.yaml", "essay-cantonese.txt")),
    "rime-bopomofo": ("6085c9a38a4a728047862b33d67eee18aa86f3b9", ()),
}

def source_snapshot(item):
    name, (commit, wanted) = item
    url = f"https://codeload.github.com/rime/{name}/tar.gz/{commit}"
    with urllib.request.urlopen(url, timeout=60) as response, tarfile.open(fileobj=io.BytesIO(response.read())) as archive:
        selected = {}
        for entry in archive:
            parts = entry.name.split("/")
            if len(parts) != 2 or not entry.isfile():
                continue
            name_in_root = parts[1]
            if name_in_root in wanted or name_in_root.startswith("LICENSE") or name_in_root == "AUTHORS":
                selected[name_in_root] = archive.extractfile(entry).read()
        missing = set(wanted) - selected.keys()
        if missing:
            raise ValueError(f"{name} missing files: {sorted(missing)}")
    return name, selected

def make_stage(dest):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError(f"Stage must be empty: {dest}")
    shutil.copytree(APP / "rime", dest, dirs_exist_ok=True)
    for name in ("english", "nihongo-r", "zrm2000"):
        shutil.copyfile(REPO / f"{name}.schema.yaml", dest / f"{name}.schema.yaml")
        if name != "nihongo-r":
            shutil.copyfile(REPO / f"{name}.dict.yaml", dest / f"{name}.dict.yaml")
    with zipfile.ZipFile(REPO / "nihongo-r.dict.yaml.zip") as archive:
        (dest / "nihongo-r.dict.yaml").write_bytes(archive.read("nihongo-r.dict.yaml"))
    notices = dest / "licenses"
    notices.mkdir()
    shutil.copyfile(REPO / "LICENSE", notices / "LRime-LICENSE")
    note = ["Upstream dictionaries and spelling rules", ""]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for name, files in pool.map(source_snapshot, UPSTREAM.items()):
            note.append(f"{name}: https://github.com/rime/{name}/tree/{UPSTREAM[name][0]}")
            for fname, data in files.items():
                path = notices / f"{name}-{fname}" if fname.startswith("LICENSE") or fname == "AUTHORS" else dest / fname
                path.write_bytes(data)
    note.extend([
        "", "LRime / original English and Japanese dictionary credits:",
        "https://github.com/lippmann/lrime",
        "nihongo-r dictionary header credits Mozc IME and corrections by Sim Cheon Hyeong.",
        "The bundled English and ZRM2000 files retain the original LRime source headers.",
    ])
    (notices / "SOURCES.txt").write_text("\n".join(note) + "\n", encoding="utf-8")

def archive_stage(dest, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=8) as archive:
        for path in sorted(dest.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo(path.relative_to(dest).as_posix(), (2026, 12, 10, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes(), compresslevel=8)
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
    print(f"{output} ({output.stat().st_size:,} bytes)")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--stage", type=Path, required=True)
    p.add_argument("--zip", type=Path)
    args = p.parse_args()
    make_stage(args.stage.resolve())
    if args.zip:
        archive_stage(args.stage.resolve(), args.zip.resolve())

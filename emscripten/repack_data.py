#!/usr/bin/env python3
"""只重打包数据：改了 espeak-ng-data（音色 voices、phsource 音素表、lang、dict）之后，
不必用 emscripten 重编 espeakng.worker.js，只需要重打包 espeakng.worker.data，
并更新 worker.js 里内嵌的文件清单（文件名 + 起止偏移）。

用法（Windows / Linux 均可，纯 Python 标准库）：

    python emscripten/repack_data.py \
        --data-dir espeak-ng-data \
        --worker-js ../zhongwen-rust/duyin-web/src/js/espeakng.worker.js \
        --out-data ../zhongwen-rust/duyin-web/src/js/espeakng.worker.data

说明：
* 等价于 emscripten/Makefile 里 file_packager 那一步（虚拟路径 /usr/local/share/espeak-ng-data，
  排除 mbrola_ph 与 phondata-manifest，打包为未压缩的拼接数据 + loadPackage({...}) 元数据）。
* worker.js 里的引擎代码不动，只替换 `loadPackage({...})` 的参数（元数据 JSON）；
  若引擎 C 代码有改动（wavegen.c 等），仍须用 emscripten 重新构建（见 BUILD-ZHONGWEN.md）。
"""
import argparse
import json
import os
import sys

VIRTUAL_ROOT = "/usr/local/share/espeak-ng-data"
EXCLUDE_NAMES = {"mbrola_ph", "phondata-manifest"}
EXCLUDE_DIRS = {"mbrola"}  # espeak-ng-data/mbrola（mbrola 语音，用不到）


def find_metadata_span(text):
    """在 worker.js 中定位 loadPackage(<JSON>) 的 JSON 起止下标 [start, end)。"""
    marker = "loadPackage({"
    idx = text.rfind(marker)
    if idx < 0:
        raise SystemExit("找不到 loadPackage({...})，worker.js 可能不是这个格式")
    start = idx + len("loadPackage(")
    i = start
    depth = 0
    while i < len(text):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return start, i + 1
        elif c == '"':
            i += 1
            while i < len(text) and text[i] != '"':
                if text[i] == "\\":
                    i += 1
                i += 1
        i += 1
    raise SystemExit("loadPackage 的 JSON 没配平")


def collect_files(data_dir):
    files = []
    for root, dirs, names in os.walk(data_dir):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
        for name in sorted(names):
            if name in EXCLUDE_NAMES:
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, data_dir).replace(os.sep, "/")
            files.append((rel, full))
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, help="espeak-ng-data 目录")
    ap.add_argument("--worker-js", required=True, help="要更新的 espeakng.worker.js")
    ap.add_argument("--out-data", required=True, help="输出的 espeakng.worker.data")
    ap.add_argument("--out-worker-js", default=None, help="默认原地更新 worker-js")
    args = ap.parse_args()

    files = collect_files(args.data_dir)
    meta_files = []
    total = 0
    with open(args.out_data, "wb") as out:
        for rel, full in files:
            size = os.path.getsize(full)
            meta_files.append(
                {
                    "filename": f"{VIRTUAL_ROOT}/{rel}",
                    "start": total,
                    "end": total + size,
                }
            )
            with open(full, "rb") as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
            total += size

    metadata = {"files": meta_files, "remote_package_size": total}

    text = open(args.worker_js, encoding="utf-8").read()
    start, end = find_metadata_span(text)
    new_meta = json.dumps(metadata, separators=(",", ":"), ensure_ascii=False)
    new_text = text[:start] + new_meta + text[end:]
    out_worker = args.out_worker_js or args.worker_js
    with open(out_worker, "w", encoding="utf-8", newline="") as f:
        f.write(new_text)

    print(f"packed {len(meta_files)} files, {total} bytes -> {args.out_data}")
    print(f"patched metadata in {out_worker}")


if __name__ == "__main__":
    sys.exit(main())

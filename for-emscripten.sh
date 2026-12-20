#!/bin/bash
# 生成 zhongwen-rust 需要的 emscripten 產物。詳見 BUILD-ZHONGWEN.md（WSL2 用法見第 2c 節）。
set -e
# 需先 source emsdk_env.sh（emsdk 3.1.8）＋設好 EM_NODE_JS 指到 Node 16（見 BUILD-ZHONGWEN.md）。

# ---- 1) 原生建一次：生成 espeak-ng-data 的 phondata/phontab/phonindex/intonations/*_dict ----
# 上一輪 emscripten 留下的 ucd-tools 物件是 emscripten 格式，會讓原生連結報
# "file not recognized"（以前沒有清理，導致重跑時原生 make 靜默失敗、phsource 改了卻沒重編）：
(cd src/ucd-tools && make distclean >/dev/null 2>&1 || true)
rm -rf src/ucd-tools/src/.libs src/ucd-tools/.libs src/.libs src/libespeak-ng/.libs
rm -f src/ucd-tools/src/*.o src/ucd-tools/src/*.lo

./autogen.sh
./configure --without-async --without-mbrola --without-sonic
make clean || true   # 清掉上一輪（可能是 emscripten 格式）的 .o/.lo/.libs，避免原生連結報 file format not recognized
rm -rf src/.libs src/libespeak-ng/.libs src/ucd-tools/src/.libs
make

# ---- 2) ucd-tools 用 emscripten 重編 ----
cd src/ucd-tools
./autogen.sh
make clean
emconfigure ./configure --disable-shared
emmake make clean
emmake make

cd ../..
# ---- 3) 主庫用 emscripten 重編 ----
# 优先选项可能非必要
emconfigure ./configure --without-async --without-mbrola --without-sonic CFLAGS='-Wuninitialized -Wreturn-type -Wmissing-prototypes -Wint-conversion -Wimplicit -g -O2 -std=c99'
# 多clean，避免链接时出现文件格式不对错误
emmake make clean
cd src/ucd-tools
emmake make
cd ../..
emmake make src/libespeak-ng.la

# ---- 4) 連結 worker + 打包 espeak-ng-data ----
cd emscripten
emmake make

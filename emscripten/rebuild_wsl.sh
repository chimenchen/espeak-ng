#!/bin/bash
# 在 WSL2 Ubuntu-22.04 裡一鍵重編（emsdk 3.1.8 + Node 16），產出
# emscripten/js/{espeakng.js,espeakng.worker.js,espeakng.worker.data}
#
# 前置（一次性，詳見 BUILD-ZHONGWEN.md 第 2c 節）：
#   ~/emsdk（3.1.8 已 activate）、~/node16（Node 16.20.0）、apt 裝 autotools + python-is-python3
# 用法（在 WSL 的 repo 根目錄）：
#   bash emscripten/rebuild_wsl.sh
set -e
source "$HOME/emsdk/emsdk_env.sh" >/dev/null 2>&1
export PATH="$HOME/node16/bin:$PATH"
# 關鍵：emsdk 3.1.8 要用 Node 16；Node 18+ 會讓 emscripten 的 configure 測試失敗
export EM_NODE_JS="$HOME/node16/bin/node"
cd "$(dirname "$0")/.."
bash for-emscripten.sh
# 讓 worker.data 請求帶上 same query string (cache busting，與 worker.js 的 ?v= 同步)
python3 - <<'PYEOF'
p='emscripten/js/espeakng.worker.js'
s=open(p,encoding='utf-8',errors='replace').read()
old='var REMOTE_PACKAGE_BASE="espeakng.worker.data";'
new='var REMOTE_PACKAGE_BASE="espeakng.worker.data"+(typeof location!=="undefined"?location.search:"");'
if old in s:
    open(p,'w',encoding='utf-8',errors='replace',newline='\n').write(s.replace(old,new,1))
PYEOF
ls -l emscripten/js/espeakng.js emscripten/js/espeakng.worker.js emscripten/js/espeakng.worker.data

# 用 emscripten 构建（生成 zhongwen-rust 所需文件）

本文記錄「本 fork 的 espeak-ng」怎樣編譯成 `zhongwen-rust` 用的三個 JS/數據文件。
以前是在 Ubuntu 上照 `for-emscripten.sh` 跑的；工具鏈固定在 **emsdk 3.1.8**，不要用 latest（原因見第 6 節）。

## 0. 一句話

在 Ubuntu（或 WSL2 Ubuntu、或 `emscripten/emsdk:3.1.8` 的 Docker 容器）裡，
裝好 emsdk 3.1.8 並 `source ./emsdk_env.sh`，然後在倉庫根目錄：

```shell
bash for-emscripten.sh
```

成功後得到 `emscripten/js/espeakng.worker.js` 與 `emscripten/js/espeakng.worker.data`，
連同倉庫裡已有的 `emscripten/js/espeakng.js` 一起拷到
`zhongwen-rust/duyin-web/src/js/`，再按 zhongwen-rust 的發佈流程重編、部署。

## 1. 產物與去向

| 文件 | 來源 | 參考大小 | 說明 |
| --- | --- | --- | --- |
| `espeakng.js` | `emscripten/js/espeakng.js`（倉庫內已提交） | 2 KB | 前端包裝類（`new eSpeakNG(workerUrl, cb)`），**構建不會改它**，直接拷 |
| `espeakng.worker.js` | 構建生成 | ~850 KB | asm.js 引擎 + WebIDL glue + `post.js` + 打包數據的元數據 |
| `espeakng.worker.data` | 構建生成 | ~6.8 MB | 用 `file_packager.py` 打包的整個 `espeak-ng-data`（449 個文件） |

放到 zhongwen-rust 的位置：`duyin-web/src/js/`。
* `duyinzdic-web/index.html` 有 `<link data-trunk rel="copy-dir" href="../duyin-web/src/js" to="js">`，
  會自動複用同一份，不用另放。
* `duyin-web/index.html` 自己也是 `copy-dir href="src/js"`，發佈時 finalizer 會把 `js/` 合併到根 `dist_release/js/`。
* 這三個文件在 zhongwen-rust 裡是**入庫**的（`git ls-files duyin-web/src/js` 可見）。
* `espeakng.worker.data` 是 6.8 MB 的懶加載資源（`zhongwen_speak.js` 首次播放才拉），不要首屏加載。
* 換了這三個文件之後，必須走 zhongwen-rust 的正常發佈流程（trunk release × 5 → `wasm_build_finalizer` → 提交並 push `dist_release`），
  見 `zhongwen-rust/docs/build-and-deploy.md`；不要只手拷 js/wasm 到線上目錄。

## 2. 環境準備（Ubuntu / WSL2）

```shell
sudo apt-get install -y build-essential autoconf automake libtool pkg-config python3 git curl
```

emsdk（**3.1.8**）：

```shell
git clone https://github.com/emscripten-core/emsdk.git
cd emsdk
./emsdk install 3.1.8
./emsdk activate 3.1.8
source ./emsdk_env.sh        # 只在當前 shell 生效；新開終端要重來
emcc --version               # 應為 3.1.8
```

Docker 替代（推薦，環境固定、不污染系統；任何有 Docker 的機器都行，包括 Windows）：

```shell
docker run --rm -it -v /path/to/espeak-ng:/src emscripten/emsdk:3.1.8 bash
apt-get update && apt-get install -y autoconf automake libtool pkg-config   # 如容器裡缺 autotools
cd /src && bash for-emscripten.sh
```

> 在 Windows 原生（git-bash）**不能**構建：需要 autotools + `emconfigure`/`emmake` 的 Linux shell 環境。

## 2b. 不想切 Ubuntu：Windows 下的三條路

完整的 `for-emscripten.sh` 需要 autotools + emconfigure/emmake（Linux shell），
**Windows 原生不能直接跑**；但不需要為此切系統，三條路按推薦順序：

### 路 1：GitHub Actions（可選；本倉未內建 workflow）

若不想在本機裝任何東西，也可以在自己 fork 的 GitHub 上加一個 workflow（ubuntu-22.04）：
裝 autotools → `emsdk install 3.1.8` → `source emsdk_env.sh` → `bash for-emscripten.sh` →
把 `emscripten/js/espeakng{,.worker}.js` 和 `espeakng.worker.data` 作為 artifact 上傳，
跑完在 Actions 頁下載。**未作為內建文件提交**（未經驗証，且需要長期維護），需要時再自行添加。

### 路 2：WSL2 Ubuntu / Docker Desktop（已驗証，推薦）

* WSL2（本機已驗証可用，細節見第 2c 節）：管理員 PowerShell 跑 `wsl --install --no-distribution --web-download`（重開機一次），
  再 `wsl --install -d Ubuntu-22.04 --web-download`；之後在 Windows 終端：`wsl -d Ubuntu-22.04 -- bash -lc "cd ~/espeak-ng && bash emscripten/rebuild_wsl.sh"`
* Docker Desktop：`docker run --rm -it -v C:\Files\09hacking\lab-thinkpad\espeak-ng:/src emscripten/emsdk:3.1.8 bash`
  再在容器裡 `cd /src && bash for-emscripten.sh`。

兩者都相容第 2 節的環境要求（emsdk 3.1.8）。

### 路 3：只重打包數據（Windows + Python，改音色/音素表時夠用）

只有**改 C 代碼**（`wavegen.c`、`glue`、`post.js` 等）才需要 emcc 重編 `espeakng.worker.js`。
若只是改 `espeak-ng-data`（例如 `voices/!v/*` 音色、`lang/**`、`phsource/ph_ipa` 音素表）：

1. 用 VS2022 開 `src/windows/espeak-ng.sln` 構建出原生 `espeak-ng.exe`；
   `data.vcxproj` 的目標會跑 `--compile-intonations` / `--compile-phonemes` / `--compile=<lang>`
   重新生成 `espeak-ng-data` 裡的 `phondata`、`phontab`、`phonindex`、`intonations`、`*_dict`。
   （只改 `voices/!v/*` 或 `lang/*` 時，這一步可省：這兩個目錄的文件是直接拷進包的。）
2. 在 Windows 上用 Python 重打包並更新 worker.js 里的數據清單：
   ```shell
   python emscripten/repack_data.py \
       --data-dir espeak-ng-data \
       --worker-js ../zhongwen-rust/duyin-web/src/js/espeakng.worker.js \
       --out-data ../zhongwen-rust/duyin-web/src/js/espeakng.worker.data
   ```
   腳本做的事等價於 `file_packager` 那一步（虛擬路徑 `/usr/local/share/espeak-ng-data`，
   排除 `mbrola_ph`、`phondata-manifest`，未壓縮拼接），並把 `espeakng.worker.js` 末尾
   `loadPackage({...})` 的元數據換成新的（文件清單、start/end、`remote_package_size`）。
3. 用 zhongwen-rust 的頁面/ e2e 驗證。

驗證：拿現有的 `espeakng.worker.data` 解包再用 `repack_data.py` 重打包，
449 個文件、總大小 6,812,577 字節與原包完全一致，逐文件內容校驗 0 不一致（Windows + Python 3.14 實測）。

### 不推薦

在 MSYS2 / Cygwin 裡裝 emsdk Windows 版直接跑 `for-emscripten.sh`：autotools + libtool + emcc
的 Windows 路徑轉換坑多，環境也不可重現。

## 2c. WSL2 Ubuntu-22.04 實測記錄（2026-12，已跑通）

### 一次性安裝

```powershell
# 管理員 PowerShell（裝完要重開機一次）
wsl --install --no-distribution --web-download
# 重開機後（普通終端即可）
wsl --install -d Ubuntu-22.04 --web-download --no-launch
```

建預設用戶（避免首次啟動時互動設定）：

```shell
wsl -d Ubuntu-22.04 -u root -- bash -c "useradd -m -s /bin/bash chime; echo 'chime ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/chime; printf '[user]\ndefault=chime\n' > /etc/wsl.conf"
wsl --terminate Ubuntu-22.04
```

在 WSL 裡：

```shell
sudo apt-get update
sudo apt-get install -y build-essential autoconf automake libtool pkg-config python3 git curl unzip xz-utils \
    python-is-python3          # emscripten/Makefile 調用的是 `python`，22.04 默认只有 python3
```

emsdk 3.1.8（注：`git clone github` 有時 HTTP/2 斷流，可用 tarball `codeload.github.com/emscripten-core/emsdk/zip/refs/heads/main`）：

```shell
cd ~ && unzip emsdk.zip && mv emsdk-main emsdk && cd emsdk
./emsdk install 3.1.8 && ./emsdk activate 3.1.8
```

**關鍵坑：Node 版本。** 現在 `emsdk install 3.1.8` 会順便裝上 **Node 24**（node-24.19.0），
而 emscripten 3.1.8 生成的 JS 在 Node 18+ 上跑會报：
`TypeError: Failed to parse URL from .../conftest.wasm`（Node 18+ 自带全局 `fetch`，
emscripten 3.1.8 的 `instantiateAsync` 误用了它）→ configure 报 `cannot run C compiled programs`。
解法：另裝 Node 16.20.0 並让 emscripten 用它：

```shell
cd ~ && curl -fsSL -o node16.tar.xz https://nodejs.org/dist/v16.20.0/node-v16.20.0-linux-x64.tar.xz \
  && tar -xf node16.tar.xz && mv node-v16.20.0-linux-x64 node16
# emscripten 用環境變量 EM_NODE_JS 指定 JS 引擎（見 tools/config.py）
export PATH="$HOME/node16/bin:$PATH"
export EM_NODE_JS="$HOME/node16/bin/node"
```

**别在 /mnt/c 上直接建。** Windows 工作区是 CRLF，`for-emscripten.sh` 会被 `\r` 搞死
（报 `cd: $'src/ucd-tools\r': No such file or directory`）；在 WSL 自己的文件系統重新 clone 一份：

```shell
git clone /mnt/c/Files/09hacking/lab-thinkpad/espeak-ng ~/espeak-ng
```

之後若在 Windows 改了 espeak-ng 源碼，先 commit，再在 WSL 裡 `git -C ~/espeak-ng pull`（origin 指的就是那個 Windows 路徑）。

### 日常重建（一鍵腳本 `emscripten/rebuild_wsl.sh`）

```shell
# 在 Windows 終端（~/espeak-ng 是 WSL 裡的 Linux 文件系統副本）：
wsl -d Ubuntu-22.04 -- bash -lc "cd ~/espeak-ng && bash emscripten/rebuild_wsl.sh"
```

腳本內容：source emsdk_env → 把 `~/node16/bin` 放進 PATH 並設 `EM_NODE_JS` → `bash for-emscripten.sh` → 列出產物。
（本機 `~/rebuild.sh` 是同一份東西的早期副本，以倉庫裡的 `emscripten/rebuild_wsl.sh` 為準。）

### 實測結果

* 產物：`espeakng.js` 2,019 B（LF）/ `espeakng.worker.js` 851,503 B /
  `espeakng.worker.data` 6,812,577 B。
* 與倉庫裡舊產物對比：`.data` 文件集合、單文件大小、总大小完全一致（449 個），
  差異只有打包順序（Linux readdir 順序不同，元數據自带偏移所以無影響）；
  `worker.js` 差 57 B，因為 `file_packager` 每次生成新的隨機 `package_uuid`；
  `espeakng.js` 在 LF 正規化後完全相同（倉庫舊版是 Windows CRLF）。
* 端到端驗証：用新產物替換 `duyin-web/dist_release/js/` 後，無頭 Chrome 開 `duyin.html`，
  用 worker 合成 `[[ fha ]]`（中唐 滂 `fʰ`）、`[[ a* ]]`（南宋入聲尾 `ɾ`）、`[[ tr.a ]]`、`[[ l#a ]]`（`ɬ`）
  均能回傳音頻樣本（各 10–12 塊），無报錯。

### 重建後的驗証（必做）

把三個文件放進 `zhongwen-rust` 的**站點副本**（不要直接改 `dist_release`），
用現成腳本跑四項檢查：新舊 worker 逐樣本一致、嗓音齊全、全音系無 `ERROR(` 且能合成、定點導出 WAV。
步驟見 `zhongwen-rust/tools/e2e/README.md` 的「驗證 espeakng 新產物」一節，
腳本為 `zhongwen-rust/tools/e2e/verify_espeak_build.mjs`。
（2026-12 基線：新舊一致 10/10；全音系 57/67 通過，10 個失敗均為既有的 `[JS] 推導…` 方案。）

## 3. `for-emscripten.sh` 做了什麼（四個階段）

```shell
./autogen.sh && ./configure --without-async --without-mbrola --without-sonic && make
```

**階段 A：原生（gcc）編譯一次。** 目的不是用它的二進制，而是生成被 `.gitignore` 掉的
`espeak-ng-data` 編譯產物：`phondata`、`phontab`、`phonindex`、`intonations`，
以及 109 個 `*_dict`。這些要靠本機跑的 `src/espeak-ng --compile-phonemes` /
`--compile-intonations` / `--compile=<lang>` 生成（規則在 `Makefile.am`）。
後面 `file_packager` 打包的就是這個目錄。
⚠️ **不要加 `--prefix=/usr`**：默認 prefix 是 `/usr/local`，而 `emscripten/Makefile` 裡的
`EM_VIRTUAL_PATH_ESPEAKNG_DATA=/usr/local/share/espeak-ng-data` 與它對應（見第 5 節）。

```shell
cd src/ucd-tools
./autogen.sh
make clean
emconfigure ./configure --disable-shared
emmake make clean
emmake make
cd ../..
```

**階段 B：用 emscripten 編 `src/ucd-tools`**（Unicode 字符屬性工具，被 libespeak-ng 依賴）。
`--disable-shared`、先 `make clean` 是為了避免和階段 A 的原生 `.o` 混用（會出現
`file format not recognized` 之類鏈接錯誤）。

```shell
emconfigure ./configure --without-async --without-mbrola --without-sonic \
  CFLAGS='-Wuninitialized -Wreturn-type -Wmissing-prototypes -Wint-conversion -Wimplicit -g -O2 -std=c99'
emmake make clean
cd src/ucd-tools
emmake make
cd ../..
emmake make src/libespeak-ng.la
```

**階段 C：用 emscripten 重新 configure 並編 `libespeak-ng.la`**。
產物是 `src/.libs/libespeak-ng.so`（其實是 LLVM bitcode / emscripten 對象）。
`CFLAGS` 裡那串 `-W...`/`-std=c99` 是給新 clang 與老代碼的兼容選項，註釋說「可能非必要」；
多一次 `emmake make clean` 仍是為了清掉原生的 `.o`。

```shell
cd emscripten
emmake make
```

**階段 D：連結出 worker 並打包數據**（`emscripten/Makefile`）：

* `python $EMSCRIPTEN/tools/webidl_binder.py espeakng_glue.idl glue` 生成 `glue.cpp` / `glue.js`；
* 用 `em++` 把 `glue.o` + `libespeak-ng.so` 鏈接，帶 `--pre-js`（`pre.js`、`espeakng_data_package.js`）
  與 `--post-js`（`glue.js`、`post.js`），輸出 `emscripten/js/espeakng.worker.js`；
* `python $EMSCRIPTEN/tools/file_packager.py espeakng.worker.data --js-output=espeakng_data_package.js
  --preload ../espeak-ng-data@/usr/local/share/espeak-ng-data --exclude ../espeak-ng-data/mbrola_ph
  --exclude ../espeak-ng-data/phondata-manifest`
  輸出 `emscripten/js/espeakng.worker.data`（被排除的兩個：`mbrola_ph`、`phondata-manifest`）。

注意 `emscripten/js/*.js` 在 `.gitignore` 裡（倉庫只提交了 `espeakng.js` 和 `demo.js`），
所以構建產物不會污染倉庫；要提交的是拷到 zhongwen-rust 的那三份。

## 4. 驗證

構建完：

```shell
ls -l emscripten/js/
# espeakng.worker.js  ~851 KB
# espeakng.worker.data ~6.8 MB
grep -c "usr/local/share/espeak-ng-data" emscripten/js/espeakng.worker.js   # > 0
```

不依賴瀏覽器也可以解析 `.data` 的元數據（`file_packager` 會把 JSON 嵌在 worker.js 裡）：

* 文件總數約 449：`phondata`(~567 KB)、`phontab`(~105 KB)、`phonindex`(~44 KB)、`intonations`、
  109 個 `*_dict`，以及 `lang/**`、`voices/**`；
* 應**沒有** `mbrola_ph`、`phondata-manifest`；
* 自訂音色 `voices/!v/male20`、`male30`、`female35` … 都在（共 15 個 zhongwen 用的 variant）。

網頁端驗證（見 `zhongwen-rust/tools/e2e/README.md`）：

```shell
trunk --config duyin-web/Trunk.release.toml build --release
python tools/e2e/make_e2e.py duyin-web
python tools/e2e/e2e_server.py &
"$CHROME" --headless=new --disable-gpu --remote-debugging-port=9350 \
  --user-data-dir=target/cp_e2e http://localhost:8901/duyin.html &
node tools/e2e/e2e_langs.mjs 9350 duyin.html --grep 中唐
```

或直接開頁面：音色下拉應有 `男聲（20歲歌手）`、`女聲（35歲古風）` 等 15 個選項，點朗讀能出聲、Console 無報錯。

## 5. 相對上游 espeak-ng 的 hack（所以不能照上游 README 直接跑）

1. **`emscripten/Makefile`**
   * `EM_VIRTUAL_PATH_ESPEAKNG_DATA=/usr/local/share/espeak-ng-data`（上游是 `/usr/share/...`）：
     因為 `for-emscripten.sh` 裡 `configure` 沒給 `--prefix`，默認 `/usr/local`；
     `CXXFLAGS += -DESPEAK_DATA_PATH=...` 決定了 wasm 裡的默認數據路徑。
     **上游 README 第 3 步寫的 `--prefix=/usr` 不能用**，除非把這個變量也改回去。
   * `EM_CXXFLAGS=-s RESERVED_FUNCTION_POINTERS=2 --memory-init-file 0 -s FORCE_FILESYSTEM=1 -s WASM=0 -s ERROR_ON_UNDEFINED_SYMBOLS=0`
     —— 生成 **asm.js**（不生成 `.wasm`）、強制虛擬文件系統（預加載數據要用）、忽略未定義符號。
2. **`emscripten/espeakng_glue.cpp`**
   * `espeak_Synth` 的調用改成 `espeak_Synth(aText, strlen(aText)+1, 0, POS_CHARACTER, 0,
     espeakCHARS_AUTO | espeakPHONEMES | espeakENDPAUSE, NULL, NULL)`：
     走「音素輸入」模式（項目傳的就是 `[[ ... ]]` 音素串），上游是 `(aText, 0, 0, POS_CHARACTER, 0, 0, ...)`。
   * 多了一句 `printf("Synth %s\n", aText);` 調試輸出（會出現在 worker Console）。
3. **`emscripten/post.js`**
   * `synthesize()` 把文本按 `\n` 切行，逐行調 `this.synth_(line, fp)`（上游是一次調用整段）。
     zhongwen 那邊的頁面/行分隔就是 `\n`（`biaoyin.rs` 拼 `]]\n[[`），
     逐行合成可避免多行/長文本在 emscripten 下一次調用的問題。
4. **`phsource/ph_ipa`**
   * 在檔案尾複製了一份 pause / 停頓 / `?` 等音素定義（commit `3a95d812`，註釋寫
     "some phonemes were not working when using emscripten"）——emscripten 下有些音素不生效的繞法。
5. **`espeak-ng-data/voices/!v/`**
   * 新增了中文（ipa）用的 16 個音色：`male20/30/40/45/50/70`、`female15/20/25/30/35/40/50/70`、`boy10`、`girl10`
     （commit `fee54f74`）；zhongwen 的 `config.rs` 列的就是這一組。
6. **`for-emscripten.sh` 本身**
   * 原生的 `.o` 與 emscripten 的 `.o` 混用會導致鏈接報錯 → 多處 `make clean`、ucd-tools 單獨重建；
   * 首段 `./autogen.sh` + 原生 `make` 是必須的（生成 `espeak-ng-data` 編譯產物），不是可選項。
7. 其它 fork 改動（非構建專用，但影響合成結果）：`phsource/ph_ipa` 的聲母/聲調定義、
   `phsource/envelope/p_425`、`phsource/rh.wav` 改單聲道、部分 wav 重採樣到 22050。

## 6. 為什麼釘死 emsdk 3.1.8；要升級怎麼辦

這套 `emscripten/Makefile` + `post.js` 寫於 2017–2019 年（asm.js 時代），在 3.1.8 能跑通；
換新版 emcc 需要**同時**改：

* `-s RESERVED_FUNCTION_POINTERS=2`：新版已移除（3.1.38+ 直接報錯）→ 改 `-s ALLOW_TABLE_GROWTH`，
  或按新 API 重寫 `post.js` 的 `addFunction`/`removeFunction`；
* `--memory-init-file 0`：早已廢棄/移除；
* `tools/webidl_binder.py`：新版 emscripten 已移除 → 把生成的 `glue.cpp`/`glue.js` 提交進倉庫，
  或把該腳本拷進倉庫（`espeakng_glue.idl` 幾乎不用改）；
* `post.js` 用到的 `getValue`、`wrapPointer`、`addFunction`、`removeFunction`、`FS`、`Module.postRun`：
  新版需要 `-s EXPORTED_RUNTIME_METHODS=...` 顯式導出，否則運行時 undefined；
* 若改成 `-s WASM=1`：會多出 `espeakng.worker.wasm`，需要同步改 zhongwen-rust 的
  `zhongwen_speak.js` / Service Worker 緩存清單 / 部署腳本。

建議：**保持 emsdk 3.1.8**，用 `emscripten/emsdk:3.1.8` Docker 鏡像固定環境，
升級只當作獨立任務，改完用同一套 e2e + 盲聽對比。

## 7. 完整流程清單

```shell
# 1) espeak-ng（本 fork）
git clone <本倉> espeak-ng && cd espeak-ng
git checkout master
# 配 emsdk 3.1.8 並 source ./emsdk_env.sh（或進 emscripten/emsdk:3.1.8 容器）
bash for-emscripten.sh
ls -l emscripten/js/espeakng.worker.js emscripten/js/espeakng.worker.data

# 2) 拷進 zhongwen-rust
cp emscripten/js/espeakng.js \
   emscripten/js/espeakng.worker.js \
   emscripten/js/espeakng.worker.data \
   ../zhongwen-rust/duyin-web/src/js/

# 3) zhongwen-rust 發佈（詳細見 docs/build-and-deploy.md）
cd ../zhongwen-rust
trunk --config duyinzdic-web/Trunk.release.toml build --release
trunk --config duyin-web/Trunk.release.toml build --release
trunk --config yunpu-web/Trunk.release.toml build --release
trunk --config xilian-web/Trunk.release.toml build --release
trunk --config evolution-web/Trunk.release.toml build --release
cargo run --manifest-path wasm_build_finalizer/Cargo.toml --release -- --root-dir .
# 提交 dist_release 並 push（見 build-and-deploy.md）
```

## 8. 常見問題

| 現象 | 處理 |
| --- | --- |
| `emconfigure: command not found` | 沒 `source ./emsdk_env.sh`（或 emsdk 不在 PATH） |
| 鏈接時 `file format not recognized` / 一堆 undefined | 原生 `.o` 與 emscripten `.o` 混了：`emmake make clean`，ucd-tools 重新 `emconfigure` + `emmake` |
| 運行時說找不到 `espeak-ng-data` / 沒有聲音 | `EM_VIRTUAL_PATH_ESPEAKNG_DATA` 與 configure 的 prefix 不一致（見 5.1） |
| `configure: error: cannot run C compiled programs`，config.log 里 `Failed to parse URL from .../conftest.wasm` | emscripten 3.1.8 配上了 Node 18+（emsdk 現在默認裝 Node 24）：`export EM_NODE_JS=$HOME/node16/bin/node`（見 2c） |
| `for-emscripten.sh` 報 `cd: $'src/ucd-tools\r'` / `No such file or directory: './configure'` | 在 Windows 工作區（CRLF）直接跑：在 WSL 里 `git clone` 一份再用（見 2c） |
| `emmake make` 報 `python: No such file or directory` | 裝 `python-is-python3`（或把 `python` 軟鏈到 `python3`） |
| 改了 `phsource/*` 但重建後聲音沒變（`emmake make` 說 Nothing to be done） | 舊版 `for-emscripten.sh` 重跑時，原生 `make` 會因 `src/ucd-tools` 殘留 emscripten 物件而連結失敗（`file format not recognized`）且無 `set -e` 而靜默跳過 → phondata 不會重編；`emscripten/Makefile` 的 worker.data 又沒有 phondata 依賴。已修：`for-emscripten.sh` 加 `set -e` ＋先清 ucd-tools；`Makefile` 加 `$(EM_WORKER_DATA): .../phondata ...`。若用舊方式，手動 `rm emscripten/js/espeakng.worker.data` 再 `emmake make`，或 `python emscripten/repack_data.py` |
| `espeakng.worker.data` 只有幾百 KB | 階段 A 的原生 `make` 沒跑完（缺 `phondata`/`*_dict`），重新跑 `./configure && make` |
| 頁面出聲了但音色列表是空的 | `espeakng.worker.data` 裡沒帶 `voices/`（檢查第 4 節校驗） |
| 換了文件但頁面還是舊聲音 | 走完 finalizer 讓 `?v=` 版本號變；本地調試用無痕窗口或清 SW |

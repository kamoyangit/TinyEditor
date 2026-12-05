# TinyEditor

Qwen3.5-4B の GGUF モデルを `llama-cpp-python` でプロセス内に組み込み、Python コードのレビューと自然言語からのコード生成を行える Textual 製 TUI エディタです。`llama-server` や HTTP クライアントは使わず、`llama_cpp.Llama` を直接呼び出します。

## 主な機能

- **AI コードレビュー**: 選択範囲、またはカーソル行のコードを LLM に送り、バグ・可読性・性能・セキュリティの観点でレビューします。
- **自然言語からのコード生成**: 指示欄に入力した自然言語から Python コードを生成し、右ペインに表示します。
- **生成コードの挿入**: 生成結果のコードブロックをカーソル位置（選択時は選択範囲の置換）に挿入します。
- **ファイルの読み込み・保存**: UTF-8 の Python スクリプトを開いて編集し、ファイルへ保存します。既存ファイルへ保存する際は上書き確認を表示します。
- **非同期推論**: モデルのロードと推論は別スレッドで実行し、TUI がフリーズしません。

## 動作環境

- Python 3.10 以上
- `llama-cpp-python` がビルドできる環境（CMake、C++ コンパイラ）
- メモリ: 4B モデル（Q4_K_M）で約 3 GB 以上を推奨
- GPU は任意（Metal / CUDA）。CPU のみでも動作します。

## 他の OS での利用

本プロジェクトは macOS で開発・動作確認していますが、Linux と Windows でも動作する構成です。OS ごとの注意点は以下のとおりです。

| OS | `llama-cpp-python` のビルド | venv の Python | 推奨ターミナル |
| --- | --- | --- | --- |
| macOS | Xcode Command Line Tools + CMake | `.venv/bin/python` | Terminal.app / iTerm2 |
| Linux | `gcc` / `g++` + CMake | `.venv/bin/python` | 任意 |
| Windows | Visual Studio Build Tools（C++）+ CMake | `.venv\Scripts\python.exe` | Windows Terminal |

### Linux

- `build-essential`（または `gcc` / `g++`）と `cmake` をインストールしてください。
- CUDA を使う場合は CUDA Toolkit を入れたうえで、`llama-cpp-python` を CUDA 有効で再ビルドします。

```bash
sudo apt install build-essential cmake
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m src.editor
```

### Windows

- `llama-cpp-python` のビルドに **Visual Studio Build Tools の C++ ワークロード**と **CMake** が必要です。
- 仮想環境の Python は `.venv\Scripts\python.exe` です。
- ターミナルは **Windows Terminal** を推奨します。従来の `cmd.exe` では表示が乱れる場合があります。
- `Ctrl+S` がターミナルのフロー制御と衝突する環境では、`src/editor.py` の `BINDINGS` を `Ctrl+Shift+S` などに変更してください。`F5` が予約されている場合も同様です。
- 日本語入力（IME）の変換中表示はターミナル依存です。Windows Terminal で実機確認してください。
- `Path.write_text()` は `\n` を `\r\n` に変換します。Git の差分を抑えるには `git config core.autocrlf true` を設定してください。
- 読み込みは UTF-8 固定です。CP932 の Python ファイルは `UnicodeDecodeError` となり、読み込みを中止します。
- モデルファイルは約 2.6 GB です。FAT32（4 GB 制限）を避け、NTFS または exFAT を使ってください。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m src.editor
```

モデルを手動でダウンロードする場合、README の `mv` は `move`、`hf` は `.venv\Scripts\hf.exe` に読み替えてください。

#### 任意のフォルダから起動する

`bin\tinyeditor.bat` を PATH に追加すると、任意のフォルダで `tinyeditor` と入力するだけで起動できます。カレントディレクトリは維持されるため、ファイルパス欄に `.\foo.py` と入力できます。

```powershell
$dir = "$env:USERPROFILE\TinyEditor\bin"
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$dir*") {
    [Environment]::SetEnvironmentVariable("Path", "$userPath;$dir", "User")
}
```

新しいターミナルを開いてから実行します。

```powershell
cd C:\work\myproject
tinyeditor
```

`bin\tinyeditor.bat` はリポジトリルートを `PYTHONPATH` に追加し、`.venv\Scripts\python.exe -m src.editor` を実行します。`model_config.yaml` はスクリプトの位置を基準に読み込まれます。

### GPU を使う場合

`n_gpu_layers: -1` で全レイヤーを GPU にオフロードできます。GPU バックエンドを有効にして `llama-cpp-python` をビルドする必要があります。

```bash
# NVIDIA CUDA の例
CMAKE_ARGS="-DGGML_CUDA=on" .venv/bin/python -m pip install llama-cpp-python --force-reinstall --no-cache-dir
```

Windows の PowerShell では次のように指定します。

```powershell
$env:CMAKE_ARGS="-DGGML_CUDA=on"
.venv\Scripts\python.exe -m pip install llama-cpp-python --force-reinstall --no-cache-dir
```

Intel Mac の Metal バックエンドではクラッシュする場合があるため、既定は `n_gpu_layers: 0`（CPU）です。

### ベクトル DB について

本プロジェクトは ChromaDB などのベクトル DB を使用していません。将来 RAG やベクトル検索を追加する場合は、Windows での `hnswlib` のビルドや SQLite のバージョンに注意してください。

## セットアップ

```bash
cd TinyEditor
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

`pyproject.toml` からインストールする場合:

```bash
.venv/bin/python -m pip install -e .
```

`llama-cpp-python` は llama.cpp をビルドするため、初回インストールには時間がかかります。macOS では Xcode Command Line Tools、Linux では `build-essential` と `cmake` が必要です。

### モデルの準備

本プロジェクトは `unsloth/Qwen3.5-4B-GGUF` の `Qwen3.5-4B-Q4_K_M.gguf`（約 2.6 GB）を使用します。モデルファイルはリポジトリには含まれず、`.gitignore` で除外されています。モデルは Apache License 2.0 の下で提供されています。

#### 方法1: ローカルのモデルを使う

ローカルに `models/qwen3.5-4b.gguf` がある場合は、`model_config.yaml` の `model_path` を有効にします。

```yaml
model:
  repo_id: "unsloth/Qwen3.5-4B-GGUF"
  filename: "Qwen3.5-4B-Q4_K_M.gguf"
  model_path: "./models/qwen3.5-4b.gguf"
```

#### 方法2: 初回起動時に自動ダウンロードする

`huggingface_hub` をインストールし、`model_config.yaml` の `model_path` をコメントアウトします。初回起動時に `Llama.from_pretrained()` がモデルをダウンロードします。

```bash
.venv/bin/python -m pip install huggingface_hub
```

```yaml
model:
  repo_id: "unsloth/Qwen3.5-4B-GGUF"
  filename: "Qwen3.5-4B-Q4_K_M.gguf"
  # model_path: "./models/qwen3.5-4b.gguf"
```

ダウンロード先は通常 `~/.cache/huggingface/hub/` です。

#### 方法3: 手動でダウンロードして `models/` に置く

```bash
.venv/bin/python -m pip install huggingface_hub
.venv/bin/hf download unsloth/Qwen3.5-4B-GGUF \
  Qwen3.5-4B-Q4_K_M.gguf --local-dir models
mv models/Qwen3.5-4B-Q4_K_M.gguf models/qwen3.5-4b.gguf
```

`model_path` を `./models/Qwen3.5-4B-Q4_K_M.gguf` に変更する場合は `mv` は不要です。

ブラウザから取得する場合は、次の URL からダウンロードし、`models/qwen3.5-4b.gguf` として保存します。

https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf

#### 注意

- ダウンロードには約 2.6 GB の空き容量が必要です。
- モデルファイル（`*.gguf`）は `.gitignore` で除外されているため、GitHub にはアップロードされません。
- モデルの利用条件は Apache License 2.0 に従います。詳細は「[ライセンス](#ライセンス)」を参照してください。

## 使い方

```bash
.venv/bin/python -m src.editor
```

### キーバインド

| キー | 動作 |
| --- | --- |
| `Ctrl+K` | 選択範囲（未選択ならカーソル行）を AI がレビュー |
| `Ctrl+G` / `Enter`（指示欄） | 自然言語の指示からコードを生成 |
| `F5` | 直前に生成したコードをカーソル位置に挿入 |
| `Ctrl+O` / `Enter`（パス欄） | ファイルパスの Python スクリプトを読み込む |
| `Ctrl+S` | エディタの内容をファイルパスへ保存 |
| `Ctrl+Q` | 終了 |

## 設定

`model_config.yaml` でモデルと推論パラメータを設定します。

```yaml
model:
  repo_id: "unsloth/Qwen3.5-4B-GGUF"
  filename: "Qwen3.5-4B-Q4_K_M.gguf"
  model_path: "./models/qwen3.5-4b.gguf"

inference:
  n_ctx: 8192
  n_threads: 8
  n_gpu_layers: 0
  verbose: false

generation:
  temperature: 0.2
  top_p: 0.95
  max_tokens: 512
  repeat_penalty: 1.1
```

- `model_path`: ローカル GGUF のパス。設定ファイルからの相対パスで解決されます。指定時は `repo_id` / `filename` より優先されます。
- `n_gpu_layers`: GPU にオフロードするレイヤー数。`-1` で全レイヤー。Intel Mac の Metal バックエンドではクラッシュする場合があるため、既定は `0`（CPU）です。
- `generation`: `chat()` の既定の生成パラメータ。呼び出し側で上書きできます。

## テスト

テスト用の依存をインストールして実行します。

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

`EditorApp` のコード取得（選択範囲・カーソル行）、コード生成と挿入、レビュー、ファイルの読み込み・保存、モデル未ロード時のガードをヘッドレスで検証します。

## ディレクトリ構成

```text
TinyEditor/
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── model_config.yaml
├── README.md
├── LICENSE
├── AGENTS.md
├── models/
│   └── qwen3.5-4b.gguf   # ローカルのみ（.gitignore で除外）
├── bin/
│   └── tinyeditor.bat
├── tests/
│   └── test_editor.py
└── src/
    ├── editor.py            # Textual TUI
    ├── llm_engine.py        # llama-cpp-python ラッパー
    └── llama-cpp-python.py  # 単体スニペット（アプリからは未使用）
```

## 注意事項

- LLM が生成したコードは必ずレビューし、テストしてから使用してください。
- CPU 推論は GPU より時間がかかります。
- `n_gpu_layers: -1` は環境によっては Metal バックエンドでクラッシュすることがあります。その場合は `0` にしてください。
- モデルの利用条件は、モデル提供元のライセンスに従います。
- 既存ファイルへ保存する際は、上書き確認ダイアログを表示します。
- レビュー・生成プロンプトには、コード内に埋め込まれた指示に従わないよう明記しています。

## ライセンス

### 本プロジェクト

本プロジェクト（TinyEditor）は **MIT License** の下で公開されています。作成者は鴨川浩二です。全文は [`LICENSE`](LICENSE) にも収録しています。

```text
MIT License

Copyright (c) 2026 鴨川浩二

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### モデル

本プロジェクトが利用する **Qwen3.5-4B**（GGUF 版: `unsloth/Qwen3.5-4B-GGUF`）は **Apache License 2.0** の下で提供されています。Qwen3.5-4B は Alibaba Cloud（Qwen Team）によるモデルです。

- モデルカード（Unsloth GGUF）: https://huggingface.co/unsloth/Qwen3.5-4B-GGUF
- モデルカード（Qwen）: https://huggingface.co/Qwen/Qwen3.5-4B
- Apache License 2.0: https://www.apache.org/licenses/LICENSE-2.0

Apache License 2.0 の全文を本 README の末尾に掲載します。モデルを再配布する場合は、Apache License 2.0 の条件（ライセンスの同梱、変更の明示、著作権・特許・商標・帰属表示の保持など）に従ってください。

### 依存ライブラリ

| ライブラリ | ライセンス |
| --- | --- |
| llama-cpp-python | MIT |
| llama.cpp | MIT |
| Textual | MIT |
| PyYAML | MIT |
| NumPy | BSD-3-Clause |
| Jinja2 | BSD-3-Clause |
| diskcache | Apache-2.0 |
| MarkupSafe | BSD-3-Clause |
| Rich | MIT |
| Pygments | BSD-2-Clause |
| platformdirs | MIT |
| typing-extensions | PSF-2.0 |
| markdown-it-py | MIT |
| mdit-py-plugins | MIT |
| linkify-it-py | MIT |
| mdurl | MIT |

各ライブラリの詳細なライセンス条項は、それぞれの配布物に含まれる LICENSE ファイルを参照してください。

## 著作者

- 鴨川浩二

最終更新: 2026-12-05

## Apache License 2.0（Qwen3.5-4B）

以下は Qwen3.5-4B に適用される Apache License 2.0 の全文です。

```text
Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```

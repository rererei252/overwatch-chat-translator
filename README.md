# Overwatch Chat Translator

Overwatch 2 のマッチングで遭遇する **日本語 / 韓国語 / 中国語 / 英語** のチャットを、画面キャプチャ + OCR + DeepL 翻訳でリアルタイムに日本語化する Windows 向けデスクトップアプリです。

フルスクリーン排他モードで動作する Overwatch 2 を **DXGI Desktop Duplication** でキャプチャし、ローカル OCR (PaddleOCR) でテキストを抽出、DeepL API で翻訳してサブモニターに表示します。ゲームプロセスへのフックは行わないため Defense Matrix の対象にはなりません。

---

## 動作要件

- **OS**: Windows 10 / 11 (64bit)
- **GPU**: DirectX 11 以上対応 (NVIDIA 推奨、CUDA 利用時は OCR が高速)
- **DeepL API キー**: [DeepL API Free](https://www.deepl.com/ja/pro-api) で取得 (無料・月50万文字まで)
- **モニター**: 翻訳結果表示用にサブモニターを推奨

---

## インストール (利用者向け)

1. [Releases](https://github.com/rererei252/overwatch-chat-translator/releases) から最新の `OverwatchChatTranslator-vX.Y.Z.zip` をダウンロード
2. 任意のフォルダに展開
3. `OverwatchChatTranslator.exe` を起動
4. 初回起動時に開く設定ダイアログで以下を入力
   - DeepL API キー
   - チャット領域 (画面上でマウスドラッグして指定)
   - 翻訳結果を表示するモニター
5. 「Start」を押すとキャプチャ → OCR → 翻訳ループが開始されます

---

## 開発者向けセットアップ

### 必要なもの

- Python 3.11 (3.12/3.13 は PaddlePaddle が未対応)
- Git

### 手順

```powershell
git clone https://github.com/rererei252/overwatch-chat-translator.git
cd overwatch-chat-translator

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

copy config.example.yaml config.yaml
# config.yaml の deepl_api_key を編集

python -m src.main
```

### GPU (CUDA) で OCR を高速化する場合

PaddlePaddle GPU 版を別途インストールしてください:

```powershell
pip uninstall paddlepaddle
pip install paddlepaddle-gpu==2.6.1 -f https://www.paddlepaddle.org.cn/whl/windows/mkl/avx/stable.html
```

CUDA Toolkit と cuDNN が必要です (RTX 5070 Ti なら CUDA 12.x)。

---

## ビルド (.exe 化)

```powershell
pip install pyinstaller
pyinstaller --noconfirm --windowed --name OverwatchChatTranslator `
  --add-data "assets;assets" `
  src/main.py
```

成果物は `dist/OverwatchChatTranslator/` 配下に生成されます。

---

## ライセンス

MIT License - [LICENSE](LICENSE) を参照

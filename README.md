# mm-sim

狂気山脈登山シミュレーター

クトゥルフ神話TRPG『狂気山脈 ～邪神の山嶺～』の登山シナリオをシミュレーションするPythonアプリケーションです。

## 概要

PC3人+NPC3人の6人パーティで標高3,000mから10,363mの登頂を目指します。
TRPGルールに忠実に以下のシステムを再現しています。

- 天候判定
- ナビゲート判定
- アクシデントシステム
- 装備システム
- リソース管理

## セットアップ

```bash
# 仮想環境の作成
python -m venv venv

# 仮想環境の有効化
source venv/bin/activate

# 依存関係のインストール
pip install -r requirements.txt
```

## 実行

```bash
python src/main.py
```

## テスト

```bash
pytest tests/
```

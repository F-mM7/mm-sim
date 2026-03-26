#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ランダムステータス生成 + シミュレーション実行

探索者のステータスをランダム生成してから、シミュレーションを実行します。
"""

import sys
from generator import generate_party, save_investigators_to_file

# main.pyから必要な関数をインポート
sys.path.insert(0, 'src')
from main import main as run_simulation


def main():
    """ランダムステータス生成とシミュレーション実行"""
    print("=" * 60)
    print("狂気山脈登山シミュレーター - ランダム探索者モード")
    print("=" * 60)
    print()

    # ステップ1: ランダム探索者生成
    print("【ステップ1】 探索者のステータスをランダム生成中...")
    print()
    party = generate_party(count=3, start_id=3, verbose=True)
    save_investigators_to_file(party, "data/pc.json", show_summary=True)

    print("=" * 60)
    print()

    # ステップ2: シミュレーション実行
    print("【ステップ2】 シミュレーションを開始します...")
    print("=" * 60)
    print()

    # main.pyのmain関数を直接実行
    run_simulation()


if __name__ == "__main__":
    main()

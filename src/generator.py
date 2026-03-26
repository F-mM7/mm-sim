#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""探索者ランダムステータス生成"""

import random
import json
from typing import Dict, List


def roll_3d6() -> tuple[int, List[int]]:
    """3D6でダイスロール"""
    dice = [random.randint(1, 6) for _ in range(3)]
    return sum(dice), dice


def roll_2d6_plus_6() -> tuple[int, List[int]]:
    """2D6+6でダイスロール（SIZ、INTに使用）"""
    dice = [random.randint(1, 6) for _ in range(2)]
    return sum(dice) + 6, dice


def roll_3d6_plus_3() -> tuple[int, List[int]]:
    """3D6+3でダイスロール（EDUに使用）"""
    dice = [random.randint(1, 6) for _ in range(3)]
    return sum(dice) + 3, dice


def generate_investigator_stats(verbose: bool = True) -> Dict[str, int]:
    """クトゥルフ神話TRPG基本ルールに従ってステータスをランダム生成

    Args:
        verbose: ダイスロール結果を表示するかどうか

    Returns:
        ステータスの辞書 (STR, CON, SIZ, DEX, APP, INT, POW, EDU)
    """
    # 各ステータスをロール
    str_val, str_dice = roll_3d6()
    con_val, con_dice = roll_3d6()
    siz_val, siz_dice = roll_2d6_plus_6()
    dex_val, dex_dice = roll_3d6()
    app_val, app_dice = roll_3d6()
    int_val, int_dice = roll_2d6_plus_6()
    pow_val, pow_dice = roll_3d6()
    edu_val, edu_dice = roll_3d6_plus_3()

    return {
        "STR": str_val,
        "CON": con_val,
        "SIZ": siz_val,
        "DEX": dex_val,
        "APP": app_val,
        "INT": int_val,
        "POW": pow_val,
        "EDU": edu_val,
    }


def uniform_random_partition(total: int, n_parts: int) -> List[int]:
    """Stars and Barsアルゴリズムを使用した一様ランダムな分割

    Args:
        total: 分割する総ポイント数
        n_parts: 分割する個数

    Returns:
        n_parts個の非負整数のリスト（合計がtotalになる）
    """
    if n_parts == 0:
        return []
    if n_parts == 1:
        return [total]

    # total + n_parts - 1 個の位置から n_parts - 1 個の仕切りをランダムに選ぶ
    positions = sorted(random.sample(range(1, total + n_parts), n_parts - 1))

    # 仕切り位置から各パートのサイズを計算
    divisions = []
    prev = 0
    for pos in positions:
        divisions.append(pos - prev - 1)
        prev = pos
    divisions.append(total + n_parts - 1 - prev)

    return divisions


def generate_skills_for_climber(stats: Dict[str, int]) -> Dict[str, int]:
    """登山者用の技能をランダム生成

    Args:
        stats: 基本ステータス

    Returns:
        技能の辞書
    """
    # 1. climberの技能を初期値で初期化する
    dex = stats["DEX"]
    skills = {
        "ナビゲート": 10,
        "登攀": 40,
        "応急手当": 30,
        "医学": 5,
        "聞き耳": 25,
        "目星": 25,
        "回避": dex * 2,
        "跳躍": 25,
        "追跡": 10,
        "キック": 25,
    }

    # 技能名のマッピング
    skill_names = {
        "navi": "ナビゲート",
        "climb": "登攀",
        "listen": "聞き耳",
        "spot": "目星",
        "jump": "跳躍",
        "chase": "追跡",
        "kick": "キック",
        "aid": "応急手当",
        "med": "医学",
        "dodge": "回避"
    }

    # 2. 配布可能ポイントpを、EDU×20で初期化する
    p = stats["EDU"] * 20

    # 3. 配布可能技能配列Aを初期化する
    A = ["navi", "climb", "listen", "spot", "jump", "chase", "kick", "aid"]

    # 職業技能ポイント配分（4〜6の繰り返し）
    while p > 0 and len(A) > 0:
        # 4. pをlen(A)個に一様ランダムに分割して割り振る
        n = len(A)
        divisions = uniform_random_partition(p, n)

        # まず全ポイントを減算
        p = 0

        # 各技能にポイントを割り振る
        removed_skills = []
        for i, skill_key in enumerate(A):
            skill_name = skill_names[skill_key]
            allocation = divisions[i]
            skills[skill_name] += allocation

            # 5. 99を超えた技能があれば、99まで戻し、差分をpに戻す
            if skills[skill_name] > 99:
                excess = skills[skill_name] - 99
                skills[skill_name] = 99
                p += excess
                removed_skills.append(skill_key)

        # 99に達した技能をAから削除
        for skill_key in removed_skills:
            A.remove(skill_key)

    # 7. Aに技能を追加する
    A.extend(["med", "dodge"])

    # 8. pにINT×10を加算する
    p += stats["INT"] * 10

    # 趣味技能ポイント配分（9の繰り返し）
    while p > 0 and len(A) > 0:
        # pをlen(A)個に一様ランダムに分割して割り振る
        n = len(A)
        divisions = uniform_random_partition(p, n)

        # まず全ポイントを減算
        p = 0

        # 各技能にポイントを割り振る
        removed_skills = []
        for i, skill_key in enumerate(A):
            skill_name = skill_names[skill_key]
            allocation = divisions[i]
            skills[skill_name] += allocation

            # 99を超えた技能があれば処理
            if skills[skill_name] > 99:
                excess = skills[skill_name] - 99
                skills[skill_name] = 99
                p += excess
                removed_skills.append(skill_key)

        # 99に達した技能をAから削除
        for skill_key in removed_skills:
            A.remove(skill_key)

    return skills


def generate_investigator(investigator_id: int, name: str, verbose: bool = True) -> Dict:
    """探索者データを生成

    Args:
        investigator_id: 探索者ID
        name: 探索者名
        verbose: ダイスロール結果を表示するかどうか

    Returns:
        探索者データの辞書
    """
    stats = generate_investigator_stats(verbose=verbose)
    skills = generate_skills_for_climber(stats)

    # HP = (CON + SIZ) / 2 (端数切り捨て)
    hp = (stats["CON"] + stats["SIZ"]) // 2

    # SAN = POW × 5
    sanity = stats["POW"] * 5

    # LUCK = POW × 5
    luck = stats["POW"] * 5

    return {
        "id": investigator_id,
        "name": name,
        "stats": stats,
        "hp": hp,
        "max_hp": hp,
        "sanity": sanity,
        "luck": luck,
        "skills": skills
    }


def generate_party(count: int = 3, start_id: int = 3, verbose: bool = True) -> List[Dict]:
    """探索者パーティを生成

    Args:
        count: 生成する探索者の人数
        start_id: 開始ID（NPCとの区別のため、デフォルトは3）
        verbose: ダイスロール結果を表示するかどうか

    Returns:
        探索者データのリスト
    """
    investigators = []
    for i in range(count):
        name = f"探索者{chr(65 + i)}"  # 探索者A, 探索者B, ...
        investigator = generate_investigator(start_id + i, name, verbose=verbose)
        investigators.append(investigator)

    return investigators


def save_investigators_to_file(investigators: List[Dict], filepath: str = "data/pc.json", show_summary: bool = True) -> None:
    """生成した探索者データをファイルに保存

    Args:
        investigators: 探索者データのリスト
        filepath: 保存先ファイルパス
        show_summary: サマリーを表示するかどうか
    """
    data = {"party": investigators}

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    if show_summary:
        print(f"\n→ 探索者データを {filepath} に保存しました（{len(investigators)}人）")
        print()


if __name__ == "__main__":
    # テスト実行: 3人の探索者を生成
    print("=== 探索者ランダム生成テスト ===\n")
    party = generate_party(count=3)
    save_investigators_to_file(party)

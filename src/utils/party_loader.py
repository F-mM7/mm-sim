"""パーティ読み込みユーティリティ"""
import json
import os
from typing import List, Optional
from models import Climber
from utils.party_utils import get_active_members


def load_party_from_file(filepath: str = "data/npc.json") -> List[Climber]:
    """設定ファイルからパーティを安全に読み込む

    Args:
        filepath: キャラクター設定ファイルのパス

    Returns:
        Climberのリスト

    Raises:
        FileNotFoundError: ファイルが存在しない場合
        ValueError: JSONまたはデータ形式が不正な場合
    """
    # ファイル存在チェック
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"パーティファイルが見つかりません: {filepath}")

    if not os.path.isfile(filepath):
        raise ValueError(f"指定されたパスはファイルではありません: {filepath}")

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

    except json.JSONDecodeError as e:
        raise ValueError(f"JSONの解析に失敗しました（{filepath}）: {e}")

    except UnicodeDecodeError as e:
        raise ValueError(f"ファイルのエンコーディングエラー（{filepath}）: {e}")

    except IOError as e:
        raise IOError(f"ファイルの読み込みに失敗しました（{filepath}）: {e}")

    # データ形式の基本検証
    if 'party' not in data:
        raise ValueError(f"'party'キーが見つかりません（{filepath}）")

    if not isinstance(data['party'], list):
        raise ValueError(f"'party'はリストである必要があります（{filepath}）")

    if len(data['party']) == 0:
        raise ValueError(f"パーティデータが空です（{filepath}）")

    party = []
    for i, char_data in enumerate(data['party']):
        try:
            # 必須フィールドのチェック
            required_fields = ['id', 'name', 'stats', 'skills', 'luck', 'hp', 'max_hp', 'sanity']
            for field in required_fields:
                if field not in char_data:
                    raise ValueError(f"必須フィールド '{field}' が不足しています")

            stats = char_data['stats']
            skills = char_data['skills']

            # statsの必須フィールドチェック
            required_stats = ['STR', 'CON', 'SIZ', 'DEX', 'INT', 'POW']
            for stat in required_stats:
                if stat not in stats:
                    raise ValueError(f"必須ステータス '{stat}' が不足しています")

            climber = Climber(
                id=char_data['id'],
                name=char_data['name'],
                # ステータス
                str=stats['STR'],
                con=stats['CON'],
                siz=stats['SIZ'],
                dex=stats['DEX'],
                int=stats['INT'],
                pow=stats['POW'],
                edu=stats.get('EDU', 10),  # EDUがない場合はデフォルト10
                luck=char_data['luck'],
                hp=char_data['hp'],
                max_hp=char_data['max_hp'],
                sanity=char_data['sanity'],
                # 技能（デフォルト値を設定）
                navigate=skills.get('ナビゲート', 10),
                climb=skills.get('登攀', 40),
                first_aid=skills.get('応急手当', 30),
                medicine=skills.get('医学', 5),
                listen=skills.get('聞き耳', 25),
                spot=skills.get('目星', 25),
                dodge=skills.get('回避', stats['DEX'] * 2),
                jump=skills.get('跳躍', 25)
            )
            party.append(climber)

        except Exception as e:
            raise ValueError(f"キャラクター#{i+1}（ID: {char_data.get('id', '不明')}）のデータが不正です: {e}")

    return party


def load_full_party(npc_path: str = "data/npc.json", pc_path: str = "data/pc.json") -> List[Climber]:
    """NPCとPCを読み込んで結合したパーティを作成

    Args:
        npc_path: NPCデータファイルのパス
        pc_path: PCデータファイルのパス

    Returns:
        NPC + PC を結合したClimberのリスト

    Raises:
        FileNotFoundError: ファイルが存在しない場合
        ValueError: JSONまたはデータ形式が不正な場合
    """
    try:
        npcs = load_party_from_file(npc_path)
    except FileNotFoundError:
        print(f"⚠️ 警告: NPCファイル '{npc_path}' が見つかりません。NPCなしで続行します。")
        npcs = []
    except Exception as e:
        print(f"❌ エラー: NPCファイルの読み込みに失敗しました: {e}")
        raise

    try:
        pcs = load_party_from_file(pc_path)
    except FileNotFoundError:
        print(f"⚠️ 警告: PCファイル '{pc_path}' が見つかりません。PCなしで続行します。")
        pcs = []
    except Exception as e:
        print(f"❌ エラー: PCファイルの読み込みに失敗しました: {e}")
        raise

    if not npcs and not pcs:
        raise ValueError("NPCもPCも読み込めませんでした。最低1人のキャラクターが必要です。")

    return npcs + pcs


def get_pcs(party: List[Climber]) -> List[Climber]:
    """PC（探索者）のみを取得

    Args:
        party: パーティメンバー全体

    Returns:
        PCのリスト（PCがいない場合は生存中の全員）

    Note:
        - ID 3以降がPC
        - 天候判定などでPCのみが判定を行う場合に使用
    """
    active = get_active_members(party)
    pcs = [c for c in active if c.is_pc]
    # PCがいない場合は全員で判定（フォールバック）
    return pcs if pcs else active


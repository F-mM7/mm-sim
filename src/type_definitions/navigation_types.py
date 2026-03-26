"""ナビゲーション関連の型定義"""
from typing import NamedTuple


class NavigationResult(NamedTuple):
    """ナビゲーション判定の結果"""
    scene_completed: bool  # シーンが完了したか
    has_advanced: bool  # 前進したか（停滞選択の場合False）
    last_navigate_day: int  # 最後にナビゲート判定を行った日
    navigate_current_index: int  # 現在のメンバーインデックス
    navigate_total_members: int  # 総メンバー数
    navigate_scene_index: int  # ナビゲート中のシーンインデックス
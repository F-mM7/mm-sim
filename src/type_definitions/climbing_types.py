"""クライミング関連の型定義"""
from typing import NamedTuple


class ClimbingResult(NamedTuple):
    """クライミング判定の結果"""
    is_wiped_out: bool  # 全滅したか
    reached_pitch: int  # 到達したピッチ数
    last_climbing_day: int  # 最後にクライミングした日
    current_pitch: int  # 現在のピッチ
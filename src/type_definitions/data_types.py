"""データ構造の型定義"""
from typing import TypedDict, List, Optional, Dict, Any


class ClimberData(TypedDict):
    """クライマーのJSONデータ構造"""
    name: str
    HP: int
    SAN: int
    DEX: int
    STR: int
    EDU: int
    skills: Dict[str, int]
    acted_today: bool
    is_pc: bool


class SimulationResult(TypedDict):
    """シミュレーション結果の構造"""
    success: bool
    day_count: int
    final_altitude: int
    survivors: List[str]
    death_count: int
    logs: List[Dict[str, Any]]  # SimulationLogは循環参照を避けるためDictとして定義


class WeatherDamageInfo(TypedDict):
    """天候ダメージ情報"""
    base_damage: int
    equipment_reduction: int
    final_damage: int
    affected_members: List[str]
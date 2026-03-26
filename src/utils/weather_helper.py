"""天候関連のヘルパー関数"""
from typing import Dict, Any, Callable, Optional


def get_skill_penalty_from_weather(
    weather: str,
    equipment: str,
    get_weather_modifier: Optional[Callable] = None
) -> int:
    """天候と装備から技能ペナルティを取得

    Args:
        weather: 天候
        equipment: 装備タイプ
        get_weather_modifier: 天候修正値取得関数（オプション）

    Returns:
        技能ペナルティ（負の値）
    """
    if get_weather_modifier is None:
        return 0

    weather_modifier = get_weather_modifier(weather, equipment)
    return weather_modifier.get('skill', 0)


def get_hp_damage_from_weather(
    weather: str,
    equipment: str,
    get_weather_modifier: Optional[Callable] = None
) -> int:
    """天候と装備からHP損失を取得

    Args:
        weather: 天候
        equipment: 装備タイプ
        get_weather_modifier: 天候修正値取得関数（オプション）

    Returns:
        HP損失（正の値）
    """
    if get_weather_modifier is None:
        return 0

    weather_modifier = get_weather_modifier(weather, equipment)
    return weather_modifier.get('hp_loss', 0)
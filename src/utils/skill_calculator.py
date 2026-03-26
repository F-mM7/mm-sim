"""技能値計算のヘルパー関数"""
from typing import Callable, Optional
from models.climber import Climber
from utils.penalty_calculator import PenaltyCalculator
from constants import MIN_SKILL_VALUE, MAX_SKILL_VALUE


def clamp_skill_value(value: int) -> int:
    """技能値を1-99の範囲にクリップ

    Args:
        value: 技能値

    Returns:
        1-99にクリップされた技能値
    """
    return max(MIN_SKILL_VALUE, min(MAX_SKILL_VALUE, value))


def calculate_effective_skill(
    climber: Climber,
    base_skill: int,
    weather_penalty: int = 0,
    attempt_penalty_func: Optional[Callable[[Climber], int]] = None,
    include_altitude_sickness: bool = True
) -> int:
    """実効技能値を計算（全ペナルティ適用済み）

    Args:
        climber: 探索者
        base_skill: 基本技能値
        weather_penalty: 天候ペナルティ
        attempt_penalty_func: 試行回数ペナルティ取得関数（例: PenaltyCalculator.get_climbing_penalty）
        include_altitude_sickness: 高山病ペナルティを含めるか（デフォルト: True）

    Returns:
        実効技能値（1-99にクリップ済み）

    Note:
        高山病ペナルティは climber.check_skill() 内でも自動適用されます。
        成功率の事前計算では include_altitude_sickness=True を使用してください。
        実際のロールでは check_skill() に任せるため include_altitude_sickness=False を推奨します。
    """
    # 試行回数ペナルティ
    attempt_penalty = 0
    if attempt_penalty_func is not None:
        attempt_penalty = attempt_penalty_func(climber)

    # 高山病ペナルティ
    altitude_penalty = 0
    if include_altitude_sickness:
        altitude_penalty = climber.get_altitude_sickness_penalty()

    # 合計
    total_modifier = weather_penalty + attempt_penalty + altitude_penalty
    effective_skill = base_skill + total_modifier

    # 1-99にクリップ
    return clamp_skill_value(effective_skill)
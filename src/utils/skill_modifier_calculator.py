"""技能判定の修正値計算を統一的に扱うクラス

このモジュールは、技能判定における各種修正値（装備ボーナス、天候修正、
回数ペナルティ、標高修正など）を統一的に計算します。
"""

from typing import Dict, Any, Callable
from models.climber import Climber
from models.skill import Skill
from models.weather import Weather, EquipmentType
from utils.altitude_helper import AltitudeHelper
from utils.penalty_calculator import PenaltyCalculator


class SkillModifierCalculator:
    """技能判定の修正値を統一的に計算するクラス

    各種コンテキスト情報（天候、装備、標高、試行回数など）に基づいて、
    技能判定の修正値を一括で計算します。

    使用例:
        context = {
            'weather': Weather.BLIZZARD,
            'equipment': EquipmentType.LIGHT_FAST,
            'altitude': 8500,
            'attempt_count': 2,
        }
        modifier = SkillModifierCalculator.calculate_total_modifier(
            climber, skill, context
        )
    """

    @staticmethod
    def calculate_total_modifier(
        climber: Climber,
        skill: Skill,
        context: Dict[str, Any]
    ) -> int:
        """コンテキストに基づいて修正値を計算

        Args:
            climber: 判定を行うクライマー
            skill: 技能（Skillオブジェクト）
            context: コンテキスト情報の辞書
                - weather (Weather): 天候
                - equipment (EquipmentType): 装備
                - altitude (int): 標高
                - attempt_count (int): その日の試行回数（クライミング・ナビゲート用）
                - get_weather_modifier (Callable): 天候修正値取得関数
                - get_equipment_bonus (Callable): 装備ボーナス取得関数

        Returns:
            int: 合計修正値

        Note:
            高山病ペナルティは Climber.check_skill() 内で自動適用されるため、
            ここでは含めません。これにより二重適用を防ぎます。
        """
        total_modifier = 0

        # 1. 装備ボーナス
        get_equipment_bonus = context.get('get_equipment_bonus')
        if get_equipment_bonus:
            total_modifier += get_equipment_bonus(skill.name)

        # 2. 天候修正
        get_weather_modifier = context.get('get_weather_modifier')
        weather = context.get('weather')
        if get_weather_modifier and weather:
            total_modifier += get_weather_modifier(weather, skill)

        # 3. 回数ペナルティ（クライミング・ナビゲート）
        attempt_count = context.get('attempt_count', 0)
        total_modifier += SkillModifierCalculator._get_attempt_penalty(skill, attempt_count)

        # 4. 標高修正（デスゾーンでの幸運判定）
        altitude = context.get('altitude', 0)
        total_modifier += SkillModifierCalculator._get_altitude_modifier(skill, altitude)

        # 高山病ペナルティは check_skill() で自動適用されるため、ここでは含めない

        return total_modifier

    @staticmethod
    def _get_attempt_penalty(skill: Skill, attempt_count: int) -> int:
        """試行回数に応じたペナルティを計算

        Args:
            skill: 技能
            attempt_count: 試行回数

        Returns:
            int: ペナルティ値（負の値）
        """
        if attempt_count <= 0:
            return 0

        if skill.id == "climb":
            return -PenaltyCalculator.calculate_climbing_penalty(attempt_count)
        elif skill.id == "navigate":
            return -PenaltyCalculator.calculate_navigate_penalty(attempt_count)

        return 0

    @staticmethod
    def _get_altitude_modifier(skill: Skill, altitude: int) -> int:
        """標高に応じた修正値を計算

        現在はデスゾーン（8,000m以上）での幸運判定のみ対応。

        Args:
            skill: 技能
            altitude: 標高

        Returns:
            int: 修正値
        """
        # デスゾーン（8,000m超）での幸運判定修正
        if skill.id == "luck":
            return AltitudeHelper.get_luck_modifier(altitude)

        return 0

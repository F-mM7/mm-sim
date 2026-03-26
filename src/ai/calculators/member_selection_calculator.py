"""メンバー選択計算エンジン"""

from typing import List, Optional, Callable
from models.climber import Climber
from models.weather import Weather
from utils.party_utils import get_active_members
from utils.penalty_calculator import PenaltyCalculator
from utils.skill_calculator import calculate_effective_skill


class MemberSelectionCalculator:
    """メンバー選択計算エンジン"""

    @staticmethod
    def find_best_member_for_action(
        party: List[Climber],
        action_type: str,
        weather: Weather,
        equip_bonus: int,
        get_weather_modifier_func: Callable[[Weather, str], int],
        reset_penalty: bool = False
    ) -> Optional[Climber]:
        """肩代わりを考慮した最良のメンバーを見つける

        既存のDecisionMaker.find_best_member_for_actionの内容を移植
        """
        active_party = get_active_members(party)
        if not active_party:
            return None

        weather_mod = get_weather_modifier_func(weather, action_type)

        best_member = None
        best_rate = -1

        for member in active_party:
            # 技能値を取得
            if action_type == "navigate":
                skill = member.navigate
                penalty_func = None if reset_penalty else PenaltyCalculator.get_navigate_penalty
            elif action_type == "climb":
                skill = member.climb
                penalty_func = None if reset_penalty else PenaltyCalculator.get_climbing_penalty
            else:
                continue

            # 修正後成功率を計算（高山病ペナルティを含む）
            success_rate = calculate_effective_skill(
                member,
                skill,
                weather_penalty=weather_mod + equip_bonus,
                attempt_penalty_func=penalty_func,
                include_altitude_sickness=True
            )

            if success_rate > best_rate:
                best_rate = success_rate
                best_member = member

        return best_member
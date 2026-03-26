"""停滞判定計算エンジン"""

from typing import Dict, Tuple, Callable
from models.weather import Weather
from models.climber import Climber
from models.skill import SkillRegistry
from constants import UNCHANGED_THRESHOLD
from utils.altitude_helper import AltitudeHelper
from utils.skill_calculator import clamp_skill_value


class StagnationDecisionCalculator:
    """停滞判定計算エンジン"""

    @staticmethod
    def decide_stagnation_based_on_probabilities(
        prob_improve: float,
        prob_worsen: float,
        prob_unchanged: float,
        altitude: int
    ) -> bool:
        """天候改善確率に基づいて停滞判断を行う

        既存のDecisionMaker._decide_stagnation_based_on_probabilitiesの内容を移植
        """
        if AltitudeHelper.is_death_zone(altitude):
            # デスゾーン: より慎重に判断
            condition1 = prob_improve > prob_worsen * 3
            condition2 = prob_improve > prob_unchanged * 2
            should_bivouac = condition1 and condition2
            print("  判断基準: (上昇確率 > 下降確率 × 3) AND (上昇確率 > 変化なし確率 × 2)")
            print(f"  　条件1: {prob_improve * 100:.1f}% > {prob_worsen * 3 * 100:.1f}% = {condition1}")
            print(f"  　条件2: {prob_improve * 100:.1f}% > {prob_unchanged * 2 * 100:.1f}% = {condition2}")
            print(f"  結果: {'停滞' if should_bivouac else '前進'}")
            return should_bivouac
        else:
            # 通常: より慎重に判断
            condition1 = prob_improve > prob_worsen * 2
            condition2 = prob_improve > prob_unchanged
            should_bivouac = condition1 and condition2
            print("  判断基準: (上昇確率 > 下降確率 × 2) AND (上昇確率 > 変化なし確率)")
            print(f"  　条件1: {prob_improve * 100:.1f}% > {prob_worsen * 2 * 100:.1f}% = {condition1}")
            print(f"  　条件2: {prob_improve * 100:.1f}% > {prob_unchanged * 100:.1f}% = {condition2}")
            print(f"  結果: {'停滞' if should_bivouac else '前進'}")
            return should_bivouac

    @staticmethod
    def calculate_improvement_probability(
        member: Climber,
        action_type: str,
        current_success_rate: int,
        equip_bonus: int,
        weather_probs: Dict[Weather, float],
        get_weather_modifier_func: Callable
    ) -> Tuple[float, float, float, Dict[Weather, Tuple[float, int]]]:
        """翌日に成功率が上昇する確率と下降する確率を計算

        既存のDecisionMaker.calculate_improvement_probabilityの内容を移植
        """
        prob_improve = 0.0
        prob_worsen = 0.0
        prob_unchanged = 0.0
        details = {}

        for weather, weather_prob in weather_probs.items():
            # 技能値を取得
            if action_type == "navigate":
                skill = member.navigate
                skill_obj = SkillRegistry.NAVIGATE
            elif action_type == "climb":
                skill = member.climb
                skill_obj = SkillRegistry.CLIMB
            else:
                continue

            weather_mod = get_weather_modifier_func(weather, skill_obj)

            # 翌日の成功率を計算（ペナルティは0、高山病は治った前提）
            tomorrow_rate = skill + weather_mod + equip_bonus
            tomorrow_rate = clamp_skill_value(tomorrow_rate)

            # 詳細情報を保存
            details[weather] = (weather_prob, tomorrow_rate)

            # 上昇/下降/変化なしの確率を加算
            diff = tomorrow_rate - current_success_rate
            if diff > UNCHANGED_THRESHOLD:
                prob_improve += weather_prob
            elif diff < -UNCHANGED_THRESHOLD:
                prob_worsen += weather_prob
            else:
                prob_unchanged += weather_prob

        return (prob_improve, prob_worsen, prob_unchanged, details)
"""天候システム"""
import random
from typing import List, Tuple, Dict
from models.climber import Climber
from models.weather import Weather, EquipmentType
from models.skill import Skill, SkillRegistry, SkillCategory
from utils.skill_modifier_calculator import SkillModifierCalculator
from constants import WEATHER_PENALTY_LIGHT, WEATHER_PENALTY_MODERATE, WEATHER_PENALTY_SEVERE, WEATHER_PENALTY_BLIZZARD


class WeatherSystem:
    """天候関連の処理を管理"""

    @staticmethod
    def roll_weather(party: List[Climber], altitude: int, scene_number: int = None) -> Tuple[Weather, List[Tuple[Climber, bool, int]]]:
        """天候判定（探索者全員が幸運ロール）

        Args:
            party: パーティメンバー
            altitude: 現在の標高
            scene_number: シーン番号（ショゴス乗越判定用、省略可）

        Returns:
            Tuple[Weather, List[Tuple[Climber, bool, int]]]: 天候と判定結果のリスト
        """
        # 探索者（PC）のみが天候判定を行う
        from utils import get_pcs
        pcs = get_pcs(party)

        # 幸運技能オブジェクト
        luck_skill = SkillRegistry.LUCK

        # 各PCが幸運判定（デスゾーン修正は統一的な仕組みで自動適用）
        results = []
        for pc in pcs:
            # 統一的な修正値計算（デスゾーンの場合は-30%が自動適用される）
            context = {
                'altitude': altitude,
                'weather': None,  # 天候判定自体には天候修正は不要
                'get_weather_modifier': lambda w, s: 0,
                'get_equipment_bonus': lambda s: 0
            }
            luck_modifier = SkillModifierCalculator.calculate_total_modifier(pc, luck_skill, context)
            success, roll = pc.check_skill(pc.luck, luck_modifier)
            results.append((pc, success, roll))

        # 失敗者数で天候を決定
        failure_count = sum(1 for _, success, _ in results if not success)
        if failure_count == 0:
            weather = Weather.CLEAR
        elif failure_count == 1:
            weather = Weather.SNOW
        elif failure_count == 2:
            weather = Weather.WIND
        else:  # 3人以上失敗
            weather = Weather.BLIZZARD

        # ショゴス乗越（シーン7）では天候を1段階悪化
        if scene_number == 7:
            weather = WeatherSystem.worsen_weather(weather)

        return weather, results

    @staticmethod
    def worsen_weather(weather: Weather) -> Weather:
        """天候を1段階悪化させる

        Args:
            weather: 現在の天候

        Returns:
            Weather: 悪化後の天候
        """
        if weather == Weather.CLEAR:
            return Weather.SNOW
        elif weather == Weather.SNOW:
            return Weather.WIND
        elif weather == Weather.WIND:
            return Weather.BLIZZARD
        else:  # BLIZZARD
            return Weather.BLIZZARD  # これ以上悪化しない

    @staticmethod
    def calculate_weather_damage(weather: Weather, equipment: EquipmentType) -> Dict[str, int]:
        """天候によるダメージを計算（適用はしない）

        Args:
            weather: 天候
            equipment: 装備タイプ

        Returns:
            Dict[str, int]: {
                'damage': 最終ダメージ量,
                'dice_result': ダイス結果,
                'reduction': 軽減値
            }
        """
        damage_reduction = 1 if equipment == EquipmentType.LIGHT_FAST else 0

        if weather == Weather.CLEAR:
            dice_result = 0
        elif weather == Weather.SNOW:
            dice_result = random.randint(1, 2)
        elif weather == Weather.WIND:
            dice_result = random.randint(1, 3)
        else:  # BLIZZARD
            dice_result = random.randint(1, 6)

        damage = max(0, dice_result - damage_reduction)

        return {
            'damage': damage,
            'dice_result': dice_result,
            'reduction': damage_reduction
        }

    @staticmethod
    def get_weather_modifier(weather: Weather, skill: Skill) -> int:
        """天候による技能修正値

        Args:
            weather: 天候
            skill: 技能（Skillオブジェクト）

        Returns:
            int: 修正値

        使用例:
            modifier = WeatherSystem.get_weather_modifier(weather, SkillRegistry.CLIMB)
        """

        if weather == Weather.CLEAR:
            return 0
        elif weather == Weather.SNOW:
            # 降雪: ナビゲート軽度ペナルティ、知覚系技能中程度ペナルティ、その他0%
            if skill.id == "navigate":
                return WEATHER_PENALTY_LIGHT
            elif skill.category == SkillCategory.PERCEPTION:
                return WEATHER_PENALTY_MODERATE
            else:
                return 0
        elif weather == Weather.WIND:
            # 強風: ナビゲート重度ペナルティ、知覚系技能重度ペナルティ、運動系技能重度ペナルティ、その他技能0%
            if skill.id == "navigate":
                return WEATHER_PENALTY_SEVERE
            elif skill.category in [SkillCategory.PERCEPTION, SkillCategory.ATHLETIC]:
                return WEATHER_PENALTY_SEVERE
            else:
                return 0  # その他技能（idea, luck等）はペナルティなし
        else:  # BLIZZARD
            # 猛吹雪: 全技能ペナルティ
            return WEATHER_PENALTY_BLIZZARD

"""ダメージ処理統一ヘルパー"""
import random
from typing import Optional, Callable
from models.climber import Climber
from models.weather import Weather, EquipmentType
from systems.weather_system import WeatherSystem
from utils.dice_roller import DiceRoller


class DamageHelper:
    """ダメージ処理統一ヘルパー

    各種ダメージ処理を統一的に扱うためのヘルパークラス。
    ログ出力とダメージ適用を一元管理する。
    """

    @staticmethod
    def apply_weather_damage(
        climber: Climber,
        weather: Weather,
        equipment: EquipmentType,
        prefix: str = ""
    ) -> int:
        """天候ダメージを適用

        Args:
            climber: 対象クライマー
            weather: 現在の天候
            equipment: 装備タイプ
            prefix: ログ出力の接頭辞

        Returns:
            実際に受けたダメージ量
        """
        weather_damage_info = WeatherSystem.calculate_weather_damage(weather, equipment)
        weather_damage = weather_damage_info['damage']
        dice_result = weather_damage_info['dice_result']
        reduction = weather_damage_info['reduction']

        # ダメージがある場合、またはダイス目が出た場合のみ処理・出力
        if weather_damage > 0 or dice_result > 0:
            old_hp = climber.hp
            climber.take_damage(weather_damage)

            if reduction > 0:
                print(f"{prefix}→ 天候ダメージ: {dice_result} - {reduction}(軽減) = {weather_damage} (耐久力:{old_hp}→{climber.hp})")
            else:
                print(f"{prefix}→ 天候ダメージ: {weather_damage} (耐久力:{old_hp}→{climber.hp})")

        return weather_damage

    @staticmethod
    def apply_death_zone_damage(
        climber: Climber,
        prefix: str = ""
    ) -> int:
        """デスゾーンダメージを適用（1D3固定）

        Args:
            climber: 対象クライマー
            prefix: ログ出力の接頭辞

        Returns:
            実際に受けたダメージ量
        """
        death_zone_damage = random.randint(1, 3)
        old_hp = climber.hp
        climber.take_damage(death_zone_damage)
        print(f"{prefix}デスゾーンダメージ: {climber.name} -{death_zone_damage} (耐久力:{old_hp}→{climber.hp})")
        return death_zone_damage

    @staticmethod
    def apply_fixed_damage(
        climber: Climber,
        damage: int,
        source: str,
        prefix: str = "",
        log_event: Optional[Callable] = None
    ) -> int:
        """固定ダメージを適用

        Args:
            climber: 対象クライマー
            damage: ダメージ量
            source: ダメージ源（ログ用）
            prefix: ログ出力の接頭辞
            log_event: イベントログ関数（オプション）

        Returns:
            実際に受けたダメージ量
        """
        climber.take_damage(damage)
        if log_event:
            log_event(f"{prefix}{source}: {climber.name}",
                     {"ダメージ": damage, "残りHP": climber.hp})
        return damage

    @staticmethod
    def apply_dice_damage(
        climber: Climber,
        dice_notation: str,
        source: str,
        prefix: str = "",
        log_event: Optional[Callable] = None
    ) -> int:
        """ダイスダメージを適用

        Args:
            climber: 対象クライマー
            dice_notation: ダイス記法（例: "1D6", "2D6", "1D3", "4D6"）
            source: ダメージ源（ログ用）
            prefix: ログ出力の接頭辞
            log_event: イベントログ関数（オプション）

        Returns:
            実際に受けたダメージ量
        """
        damage = DiceRoller.roll(dice_notation)
        climber.take_damage(damage)

        if log_event:
            log_event(f"{prefix}{source}: {climber.name}",
                     {"ダメージ": f"{dice_notation}={damage}", "残りHP": climber.hp})

        return damage

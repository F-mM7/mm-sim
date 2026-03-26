"""標高関連の判定と計算を統一的に扱うヘルパー"""
import random
from constants import DEATH_ZONE_ALTITUDE, LUCK_MODIFIER_DEATH_ZONE


class AltitudeHelper:
    """標高関連の判定と計算を統一的に扱うヘルパー

    このクラスは標高に応じた以下の処理を提供：
    - デスゾーン判定（> 8000m）
    - デスゾーン到達判定（== 8000m）
    - 自然回復量計算
    - 幸運判定修正値取得
    """

    @staticmethod
    def is_death_zone(altitude: int) -> bool:
        """デスゾーン判定（標高 > 8000m）

        デスゾーンでは以下の影響がある：
        - 幸運判定に-30%修正
        - 停滞判断の基準が厳しくなる
        - 自然回復なし
        - デスゾーンダメージ（1D3）を受ける

        Args:
            altitude: 現在の標高

        Returns:
            True: デスゾーン（標高8000m超）
            False: デスゾーン外
        """
        return altitude > DEATH_ZONE_ALTITUDE

    @staticmethod
    def is_at_death_zone(altitude: int) -> bool:
        """デスゾーン到達判定（標高 == 8000m）

        デスゾーン到達時の特別処理：
        - 自然回復: 1 HP（固定）
        - 装備をLight & Fastに切り替え

        Args:
            altitude: 現在の標高

        Returns:
            True: デスゾーン到達（標高8000mちょうど）
            False: その他の標高
        """
        return altitude == DEATH_ZONE_ALTITUDE

    @staticmethod
    def calculate_recovery_amount(altitude: int) -> int:
        """標高に応じた自然回復量を計算（ダイスロール含む）

        回復量ルール：
        - 標高 < 8000m: 1D3回復（1〜3 HP）
        - 標高 == 8000m: 1回復（固定）
        - 標高 > 8000m: 0回復（デスゾーン）

        Args:
            altitude: 現在の標高

        Returns:
            回復量（0〜3 HP）

        使用例:
            recovery = AltitudeHelper.calculate_recovery_amount(altitude)
            if recovery > 0:
                climber.heal(recovery)
        """
        if altitude > DEATH_ZONE_ALTITUDE:
            # デスゾーン超: 回復なし
            return 0
        elif altitude == DEATH_ZONE_ALTITUDE:
            # デスゾーン到達: 酸素が薄い
            return 1
        else:
            # 通常: 1D3回復
            return random.randint(1, 3)

    @staticmethod
    def get_luck_modifier(altitude: int) -> int:
        """標高に応じた幸運判定修正値を取得

        修正値ルール：
        - 標高 > 8000m: -30%
        - 標高 <= 8000m: 0%

        Args:
            altitude: 現在の標高

        Returns:
            幸運判定修正値（-30 or 0）

        使用例:
            luck_modifier = AltitudeHelper.get_luck_modifier(altitude)
            adjusted_luck = max(1, min(100, climber.luck + luck_modifier))
        """
        return LUCK_MODIFIER_DEATH_ZONE if altitude > DEATH_ZONE_ALTITUDE else 0

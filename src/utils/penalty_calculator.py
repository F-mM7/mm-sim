"""ペナルティ計算ユーティリティ

TRPGの判定回数ペナルティを統一的に扱うモジュール。
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models.climber import Climber

from constants import CLIMBING_PENALTY_PER_ATTEMPT, NAVIGATE_PENALTY_PER_ATTEMPT


class PenaltyCalculator:
    """判定回数ペナルティを統一的に計算するクラス"""

    # ========================================
    # 試行回数から直接計算するメソッド
    # ========================================

    @staticmethod
    def calculate_climbing_penalty(attempt_count: int) -> int:
        """クライミング判定回数によるペナルティ値を計算

        Args:
            attempt_count: 試行回数

        Returns:
            ペナルティ値（常に0以上）

        使用例:
            >>> PenaltyCalculator.calculate_climbing_penalty(2)
            40  # 20 * 2
        """
        return attempt_count * CLIMBING_PENALTY_PER_ATTEMPT

    @staticmethod
    def calculate_navigate_penalty(attempt_count: int) -> int:
        """ナビゲート判定回数によるペナルティ値を計算

        Args:
            attempt_count: 試行回数

        Returns:
            ペナルティ値（常に0以上）

        使用例:
            >>> PenaltyCalculator.calculate_navigate_penalty(3)
            30  # 10 * 3
        """
        return attempt_count * NAVIGATE_PENALTY_PER_ATTEMPT

    # ========================================
    # Climberオブジェクトから取得するメソッド
    # ========================================

    @staticmethod
    def get_climbing_penalty(climber: "Climber") -> int:
        """クライマーの登攀試行回数に基づくペナルティを取得

        Args:
            climber: クライマー

        Returns:
            ペナルティ値（常に0以上）

        使用例:
            >>> climber.climbing_attempts_today = 2
            >>> PenaltyCalculator.get_climbing_penalty(climber)
            40  # 20 * 2
        """
        return PenaltyCalculator.calculate_climbing_penalty(climber.climbing_attempts_today)

    @staticmethod
    def get_navigate_penalty(climber: "Climber") -> int:
        """クライマーのナビゲート試行回数に基づくペナルティを取得

        Args:
            climber: クライマー

        Returns:
            ペナルティ値（常に0以上）

        使用例:
            >>> climber.navigate_attempts_today = 3
            >>> PenaltyCalculator.get_navigate_penalty(climber)
            30  # 10 * 3
        """
        return PenaltyCalculator.calculate_navigate_penalty(climber.navigate_attempts_today)

    # ========================================
    # 実効技能値を計算するメソッド
    # ========================================

    @staticmethod
    def get_effective_climbing_skill(climber: "Climber") -> int:
        """ペナルティを考慮した実効登攀技能値を取得

        Args:
            climber: クライマー

        Returns:
            実効登攀技能値（ペナルティ適用後）

        Note:
            既存コードとの互換性のため、下限制限は行いません。
            ペナルティが技能値を超える場合は負の値を返します。

        使用例:
            >>> climber.climb = 50
            >>> climber.climbing_attempts_today = 2
            >>> PenaltyCalculator.get_effective_climbing_skill(climber)
            10  # 50 - (20 * 2) = 10
        """
        penalty = PenaltyCalculator.get_climbing_penalty(climber)
        return climber.climb - penalty

    @staticmethod
    def get_effective_navigate_skill(climber: "Climber") -> int:
        """ペナルティを考慮した実効ナビゲート技能値を取得

        Args:
            climber: クライマー

        Returns:
            実効ナビゲート技能値（ペナルティ適用後）

        Note:
            既存コードとの互換性のため、下限制限は行いません。
            ペナルティが技能値を超える場合は負の値を返します。

        使用例:
            >>> climber.navigate = 60
            >>> climber.navigate_attempts_today = 1
            >>> PenaltyCalculator.get_effective_navigate_skill(climber)
            50  # 60 - (10 * 1) = 50
        """
        penalty = PenaltyCalculator.get_navigate_penalty(climber)
        return climber.navigate - penalty

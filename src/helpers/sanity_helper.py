"""正気度判定ヘルパー

正気度判定の実行、ログ出力などを統一的に扱うユーティリティ。
"""

import random
from typing import Tuple, Union
from models.climber import Climber
from constants import MIN_SKILL_VALUE, MAX_SKILL_VALUE


class SanityHelper:
    """正気度判定ヘルパークラス

    Call of Cthulhu ルールに基づく正気度判定を統一的に扱うユーティリティ。
    """

    @staticmethod
    def check_and_log(
        member: Climber,
        success_loss: Union[int, Tuple[int, int]],
        failure_loss: Tuple[int, int],
        loss_notation: str,
        weather_modifier: int = 0,
        prefix: str = ""
    ) -> Tuple[bool, int]:
        """正気度判定を実行してログ出力

        Args:
            member: 判定対象のメンバー
            success_loss: 成功時の喪失量
                - int: 固定値（例: 1 → 1点喪失）
                - Tuple[int, int]: ダイスロール範囲（例: (1, 4) → 1D4喪失）
            failure_loss: 失敗時の喪失量
                - Tuple[int, int]: ダイスロール範囲（例: (1, 6) → 1D6喪失）
            loss_notation: 喪失表記（例: "1/1D4"）
            weather_modifier: 天候修正値
            prefix: ログ出力の接頭辞

        Returns:
            (判定成功, 実際の喪失量) のタプル

        使用例:
            >>> # 正気度喪失 1/1D4 の場合
            >>> success, loss = SanityHelper.check_and_log(
            ...     member, 1, (1, 4), "1/1D4"
            ... )

            >>> # 正気度喪失 0/1D3 の場合
            >>> success, loss = SanityHelper.check_and_log(
            ...     member, 0, (1, 3), "0/1D3"
            ... )

            >>> # 正気度喪失 1D4/1D10 の場合
            >>> success, loss = SanityHelper.check_and_log(
            ...     member, (1, 4), (1, 10), "1D4/1D10"
            ... )

            >>> # 正気度喪失 1/1D6 の場合
            >>> success, loss = SanityHelper.check_and_log(
            ...     member, 1, (1, 6), "1/1D6"
            ... )
        """
        old_sanity = member.sanity
        modified_sanity = max(MIN_SKILL_VALUE, min(MAX_SKILL_VALUE, member.sanity + weather_modifier))

        # 正気度判定を実施（1D100 ≤ 現在のSAN値）
        roll = random.randint(1, 100)
        success = roll <= modified_sanity

        # 喪失量を決定
        if success:
            if isinstance(success_loss, tuple):
                loss = random.randint(success_loss[0], success_loss[1])
            else:
                loss = success_loss
        else:
            loss = random.randint(failure_loss[0], failure_loss[1])

        # 正気度を喪失
        member.lose_sanity(loss)

        # ログ出力
        result_str = "成功" if success else "失敗"
        log_message = (
            f"{prefix}{member.name}: SAN判定({modified_sanity}) → {roll} → {result_str} "
            f"→ SAN-{loss} [{loss_notation}] (SAN:{old_sanity}→{member.sanity})"
        )
        print(f"  {log_message}")

        return success, loss

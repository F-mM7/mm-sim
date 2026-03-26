"""ダイスロールユーティリティ

TRPG のダイスロール処理を統一的に扱うモジュール。
"""

import random


class DiceRoller:
    """ダイスロール処理を統一的に扱うクラス"""

    @staticmethod
    def roll(notation: str, log: bool = False) -> int:
        """ダイス記法でロール

        Args:
            notation: ダイス記法（例: "1D6", "2D3", "4D6"）
            log: ロールの詳細をログ出力するか（デフォルト: False）

        Returns:
            ダイスロール結果の合計値

        Raises:
            ValueError: ダイス記法が不正な場合

        使用例:
            >>> DiceRoller.roll("1D6")
            4
            >>> DiceRoller.roll("2D6", log=True)
            ダイスロール: 2D6 -> [3, 5] = 8
            8
        """
        notation = notation.upper().strip()

        # 入力検証
        if 'D' not in notation:
            raise ValueError(f"Invalid dice notation: {notation}")

        try:
            parts = notation.split('D')
            count = int(parts[0])
            sides = int(parts[1])

            if count <= 0 or sides <= 0:
                raise ValueError(f"Invalid dice count or sides: {notation}")

        except (ValueError, IndexError) as e:
            raise ValueError(f"Invalid dice notation: {notation}") from e

        # ダイスロール実行
        rolls = [random.randint(1, sides) for _ in range(count)]
        total = sum(rolls)

        # ログ出力（オプション）
        if log:
            print(f"ダイスロール: {notation} -> {rolls} = {total}")

        return total

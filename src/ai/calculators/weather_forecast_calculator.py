"""天候予測計算エンジン"""

from typing import List, Dict
from math import comb
from models.weather import Weather
from models.climber import Climber
from utils.altitude_helper import AltitudeHelper


class WeatherForecastCalculator:
    """天候予測計算エンジン（二項分布を使用）"""

    @staticmethod
    def calculate_weather_probabilities(
        party: List[Climber],
        altitude: int
    ) -> Dict[Weather, float]:
        """翌日の天候発生確率を計算

        既存のDecisionMaker.calculate_weather_probabilitiesの内容を移植
        探索者（PC）の幸運判定に基づく二項分布で天候を決定
        """
        # デスゾーン（標高8,000m超）では幸運判定に-30%修正
        luck_modifier = AltitudeHelper.get_luck_modifier(altitude)

        # 各PCの成功確率を計算
        from utils import get_pcs
        pcs = get_pcs(party)

        success_probs = []
        for pc in pcs:
            adjusted_luck = max(1, min(100, pc.luck + luck_modifier))
            success_probs.append(adjusted_luck / 100.0)

        n = len(pcs)
        avg_success_prob = sum(success_probs) / n if n > 0 else 0.5

        # 二項分布で失敗者数ごとの確率を計算
        failure_probs = {}
        for num_failures in range(n + 1):
            num_successes = n - num_failures
            prob = comb(n, num_failures) * \
                   ((1 - avg_success_prob) ** num_failures) * \
                   (avg_success_prob ** num_successes)
            failure_probs[num_failures] = prob

        # ショゴス乗越（5000-6000m）は失敗者カウント+1
        is_shogosu_pass = 5000 <= altitude < 6000

        # 天候の発生確率を計算
        weather_probs = {
            Weather.CLEAR: 0.0,
            Weather.SNOW: 0.0,
            Weather.WIND: 0.0,
            Weather.BLIZZARD: 0.0
        }

        for num_failures, prob in failure_probs.items():
            adjusted_failures = num_failures + (1 if is_shogosu_pass else 0)

            if adjusted_failures == 0:
                weather_probs[Weather.CLEAR] += prob
            elif adjusted_failures == 1:
                weather_probs[Weather.SNOW] += prob
            elif adjusted_failures == 2:
                weather_probs[Weather.WIND] += prob
            else:  # 3人以上失敗
                weather_probs[Weather.BLIZZARD] += prob

        return weather_probs
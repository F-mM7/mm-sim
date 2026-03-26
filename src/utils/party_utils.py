"""パーティフィルタリングユーティリティ"""
from typing import List, Optional
from models import Climber
from utils.penalty_calculator import PenaltyCalculator


def get_active_members(party: List[Climber]) -> List[Climber]:
    """行動中のメンバーを取得（生存かつ未脱落）

    Args:
        party: パーティメンバーのリスト

    Returns:
        行動中のメンバーのリスト（生存かつ未脱落）
    """
    return [c for c in party if c.alive and not c.retired]


def get_best_climber(
    party: List[Climber],
    include_penalty: bool = True
) -> Optional[Climber]:
    """ペナルティを考慮したベストクライマーを取得

    Args:
        party: パーティメンバー
        include_penalty: ペナルティを含めるか（デフォルト: True）

    Returns:
        最も登攀技能が高いクライマー（ペナルティ考慮後）
        全員死亡の場合はNone

    使用例:
        best = get_best_climber(active_party)
        best_tomorrow = get_best_climber(active_party, include_penalty=False)
    """
    active = get_active_members(party)
    if not active:
        return None

    if include_penalty:
        return max(active, key=lambda c: PenaltyCalculator.get_effective_climbing_skill(c))
    else:
        return max(active, key=lambda c: c.climb)


def get_best_navigator(
    party: List[Climber],
    include_penalty: bool = True,
    use_spot_alternative: bool = True,
    navigate_weather_mod: int = 0,
    spot_weather_mod: int = 0
) -> Optional[Climber]:
    """ペナルティと天候修正を考慮したベストナビゲーターを取得

    大黒壁ルールに準拠：「<ナビゲート>と<目星>の高い方で判定を行う」
    天候修正を考慮して、実効技能値が最も高いメンバーを選出

    Args:
        party: パーティメンバー
        include_penalty: ペナルティを含めるか（デフォルト: True）
        use_spot_alternative: 目星を代替技能として使用（デフォルト: True）
                             ※大黒壁ルールに準拠するため、デフォルトTrue
        navigate_weather_mod: ナビゲート技能への天候修正（デフォルト: 0）
        spot_weather_mod: 目星技能への天候修正（デフォルト: 0）

    Returns:
        最もナビゲート技能が高いメンバー（ペナルティ・天候修正考慮後）
        全員死亡の場合はNone

    使用例:
        # 大黒壁判定（ナビゲート/目星の高い方、天候修正込み）
        best = get_best_navigator(active_party, include_penalty=False,
                                 navigate_weather_mod=-10, spot_weather_mod=-20)

        # 通常のナビゲート判定（目星を使わない場合）
        best_navigate_only = get_best_navigator(active_party, use_spot_alternative=False)
    """
    active = get_active_members(party)
    if not active:
        return None

    if use_spot_alternative:
        # ナビゲートと目星の高い方を使用（大黒壁ルール）
        if include_penalty:
            return max(active, key=lambda c: max(
                PenaltyCalculator.get_effective_navigate_skill(c) + navigate_weather_mod,
                c.spot + spot_weather_mod
            ))
        else:
            return max(active, key=lambda c: max(
                c.navigate + navigate_weather_mod,
                c.spot + spot_weather_mod
            ))
    else:
        # ナビゲートのみ
        if include_penalty:
            return max(active, key=lambda c: PenaltyCalculator.get_effective_navigate_skill(c) + navigate_weather_mod)
        else:
            return max(active, key=lambda c: c.navigate + navigate_weather_mod)


def sort_by_dex(party: List[Climber], reverse: bool = True) -> List[Climber]:
    """DEX順にソートされたパーティを返す

    Args:
        party: パーティメンバー
        reverse: 降順ソート（デフォルト: True）

    Returns:
        DEX順にソートされた新しいリスト（元のリストは変更されない）

    使用例:
        sorted_party = sort_by_dex(active_party)
    """
    return sorted(party, key=lambda c: c.dex, reverse=reverse)

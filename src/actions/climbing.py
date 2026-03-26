#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""クライミングシステム"""

import random
from typing import List, Tuple, Callable, Optional, Dict, Any

from models.climber import Climber
from models.weather import Weather, EquipmentType
from models.skill import SkillRegistry
from utils.party_utils import get_active_members, get_best_climber, get_best_navigator
from utils.weather_cache import WeatherModifierCache
from utils.skill_check_helper import SkillCheckHelper
from utils.damage_helper import DamageHelper
from utils.penalty_calculator import PenaltyCalculator
from actions.climbing_context import ClimbingContext, ClimbingState, PitchResult
from utils.dice_roller import DiceRoller
from constants import (
    BELAY_SUCCESS_DAMAGE,
    INTERMEDIATE_ANCHOR_DAMAGE,
    GROUND_FALL_BASE_DICE,
    GROUND_FALL_DICE_PER_PITCH
)
from type_definitions.climbing_types import ClimbingResult


class ClimbingSystem:
    """クライミング判定システム"""

    @staticmethod
    def climbing_roll(
        party: List[Climber],
        day: int,
        last_climbing_day: int,
        climbing_current_pitch: int,
        altitude: int,
        pitch_count: int = 5,
        weather: Weather = None,
        equipment: EquipmentType = None,
        is_great_black_wall: bool = False,
        get_skill_bonus: Callable[[str], int] = None,
        get_weather_modifier: Callable[[Weather, str], int] = None,
        calculate_weather_damage: Callable[[Weather], int] = None,
        should_stagnate_climbing: Callable[[List[Climber], Climber, Weather, int, bool], bool] = None,
        log_event: Callable[[str, Optional[Dict[str, Any]]], None] = None,
        log_climbing_header: Callable[[int, int], None] = None,
    ) -> ClimbingResult:
        """クライミング・ロール（リファクタリング版）

        Args:
            party: パーティメンバーのリスト
            day: 現在の日数
            last_climbing_day: 最後にクライミング判定を行った日
            climbing_current_pitch: 現在到達しているピッチ数
            altitude: 現在の標高
            pitch_count: ピッチ数（デフォルト5）
            weather: 現在の天候（デフォルト: 快晴無風）
            is_great_black_wall: 大黒壁かどうか（デフォルト: False）
            get_skill_bonus: 装備ボーナスを取得する関数
            get_weather_modifier: 天候修正値を取得する関数
            calculate_weather_damage: 天候ダメージを計算する関数
            should_stagnate_climbing: クライミング時の停滞判断を行う関数
            log_event: イベントをログに記録する関数
            log_climbing_header: ログヘッダーを出力する関数

        Returns:
            ClimbingResult: クライミング判定の結果
                - is_wiped_out: 全滅フラグ
                - reached_pitch: 到達ピッチ数
                - last_climbing_day: 更新後のlast_climbing_day
                - current_pitch: 更新後のclimbing_current_pitch
        """
        # 新しい日の処理
        updated_last_climbing_day = ClimbingSystem._handle_new_day(party, day, last_climbing_day)

        # 生存者チェック
        active_party = get_active_members(party)
        if not active_party:
            return ClimbingResult(
                is_wiped_out=True,
                reached_pitch=0,
                last_climbing_day=updated_last_climbing_day,
                current_pitch=climbing_current_pitch
            )

        # コンテキストの作成
        context = ClimbingContext(
            party=party,
            day=day,
            altitude=altitude,
            pitch_count=pitch_count,
            weather=weather,
            equipment=equipment,
            is_great_black_wall=is_great_black_wall,
            get_skill_bonus=get_skill_bonus,
            get_weather_modifier=get_weather_modifier,
            calculate_weather_damage=calculate_weather_damage,
            should_stagnate_climbing=should_stagnate_climbing,
            log_event=log_event,
            log_climbing_header=log_climbing_header
        )

        # 状態の初期化
        state = ClimbingState(
            current_pitch=climbing_current_pitch,
            last_climbing_day=updated_last_climbing_day,
            forced_bivouac=False
        )

        # 天候修正値のキャッシュ
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # メインループ
        while state.current_pitch < pitch_count and not state.forced_bivouac:
            # 次のピッチ
            next_pitch = state.current_pitch + 1

            # 停滞判断
            equip_bonus = context.get_skill_bonus('登攀')
            next_climber = get_best_climber(party)

            if next_climber and context.should_stagnate_climbing(
                active_party, next_climber, weather, equip_bonus,
                is_great_black_wall
            ):
                state = state.set_bivouac()
                break

            # 大黒壁の特別処理
            if is_great_black_wall:
                nav_success = ClimbingSystem._handle_great_black_wall_navigation(
                    context, state, weather_mods
                )
                if not nav_success:
                    continue  # ピッチをやり直し

            # ピッチ処理
            result = ClimbingSystem._process_single_pitch(
                context, state, next_pitch, weather_mods
            )

            # 全滅チェック
            if result.is_wiped_out:
                return ClimbingResult(
                    is_wiped_out=True,
                    reached_pitch=state.current_pitch,
                    last_climbing_day=state.last_climbing_day,
                    current_pitch=state.current_pitch
                )

            # 状態更新
            state = result.new_state

            # 停滞判断
            if not result.should_continue:
                break

        # 結果返却
        if state.current_pitch >= pitch_count:
            context.log_event(f"★{context.wall_name}登攀成功", {"完登ピッチ数": pitch_count})
            return ClimbingResult(
                is_wiped_out=False,
                reached_pitch=pitch_count,
                last_climbing_day=state.last_climbing_day,
                current_pitch=state.current_pitch
            )
        else:
            return ClimbingResult(
                is_wiped_out=False,
                reached_pitch=state.current_pitch,
                last_climbing_day=state.last_climbing_day,
                current_pitch=state.current_pitch
            )

    @staticmethod
    def _handle_new_day(party: List[Climber], day: int, last_climbing_day: int) -> int:
        """新しい日の開始処理

        Args:
            party: パーティメンバー
            day: 現在の日数
            last_climbing_day: 最後にクライミング判定を行った日

        Returns:
            更新されたlast_climbing_day
        """
        if last_climbing_day != day:
            # 新しい日の最初のクライミング → 各メンバーの登攀回数と行動フラグをリセット
            for member in party:
                member.climbing_attempts_today = 0
                member.acted_today = False
            return day
        return last_climbing_day

    @staticmethod
    def _handle_great_black_wall_navigation(
        context: ClimbingContext,
        state: ClimbingState,
        weather_mods: WeatherModifierCache
    ) -> bool:
        """大黒壁でのナビゲーター判定処理

        Args:
            context: クライミングのコンテキスト
            state: 現在の状態
            weather_mods: 天候修正値のキャッシュ

        Returns:
            ナビゲーション成功ならTrue
        """
        active_party = get_active_members(context.party)

        if len(active_party) >= 3:
            # 3人以上いる場合はナビゲーターを選出
            weather_mod_navigate = weather_mods.get("navigate")
            weather_mod_spot = weather_mods.get("spot")

            navigator = get_best_navigator(
                context.party,
                include_penalty=False,
                use_spot_alternative=True,
                navigate_weather_mod=weather_mod_navigate,
                spot_weather_mod=weather_mod_spot
            )

            # 選出されたナビゲーターの実効技能値を再計算
            nav_with_weather = navigator.navigate + weather_mod_navigate
            spot_with_weather = navigator.spot + weather_mod_spot

            if nav_with_weather >= spot_with_weather:
                nav_skill_obj = SkillRegistry.NAVIGATE
                weather_mod_nav = weather_mod_navigate
            else:
                nav_skill_obj = SkillRegistry.SPOT
                weather_mod_nav = weather_mod_spot

            navigator_success, _ = SkillCheckHelper.check_and_log(
                navigator, nav_skill_obj, weather_mod_nav, prefix="[ナビゲーター] "
            )

            if not navigator_success:
                # ナビゲーター失敗 → クライマーの登攀回数をカウントし、ピッチをやり直す
                climber_for_count = get_best_climber(context.party)
                climber_for_count.climbing_attempts_today += 1
                print(f"  → ナビゲーター失敗: {climber_for_count.name}の登攀回数+1 (計{climber_for_count.climbing_attempts_today}回) → ピッチをやり直し")
                return False
            return True
        else:
            # 3人未満の場合はナビゲーター選出不可 → ペナルティ
            climber_for_penalty = get_best_climber(context.party)
            climber_for_penalty.climbing_attempts_today += 1
            print(f"[ナビゲーター] 人数不足のため選出不可 → {climber_for_penalty.name}の登攀回数+1 (計{climber_for_penalty.climbing_attempts_today}回)")
            return True  # ナビゲーターなしでも続行

    @staticmethod
    def _process_single_pitch(
        context: ClimbingContext,
        state: ClimbingState,
        pitch_num: int,
        weather_mods: WeatherModifierCache
    ) -> PitchResult:
        """単一ピッチの処理

        Args:
            context: クライミングのコンテキスト
            state: 現在の状態
            pitch_num: ピッチ番号
            weather_mods: 天候修正値のキャッシュ

        Returns:
            ピッチ処理の結果
        """
        active_party = get_active_members(context.party)

        # クライマーとビレイヤーを選択
        climber = get_best_climber(context.party)

        # ログヘッダー出力
        if context.log_climbing_header:
            context.log_climbing_header(pitch_num, context.pitch_count)

        if len(active_party) < 2:
            belayer = None
        else:
            other_members = [c for c in active_party if c.name != climber.name]
            belayer = max(other_members, key=lambda c: c.belay)

        # 装備ボーナスとペナルティ計算
        equip_bonus = context.get_skill_bonus('登攀')
        penalty = PenaltyCalculator.get_climbing_penalty(climber)
        weather_mod_climb = weather_mods.get("climb")

        # 登攀ロール
        total_modifier = equip_bonus - penalty + weather_mod_climb
        success, _ = SkillCheckHelper.check_and_log(
            climber, SkillRegistry.CLIMB, total_modifier, prefix="  ", newline=False
        )
        climber.climbing_attempts_today += 1
        climber.acted_today = True

        # 追加情報の表示
        penalty_parts = []
        if penalty > 0:
            penalty_parts.append(f"累積-{penalty}%")
        if weather_mod_climb != 0:
            penalty_parts.append(f"天候{weather_mod_climb:+d}%")
        penalty_parts.append(f"登攀{climber.climbing_attempts_today}回目")

        if success:
            new_pitch = state.current_pitch + 1
            print(f" ({new_pitch}/{context.pitch_count}ピッチ) ({', '.join(penalty_parts)})")

            # 天候ダメージ
            DamageHelper.apply_weather_damage(climber, context.weather, context.equipment, prefix="  ")

            # 成功 - ピッチを進める
            return PitchResult(
                new_state=state.advance_pitch(),
                should_continue=True
            )
        else:
            print(f" → 墜落 ({', '.join(penalty_parts)})")

            # 天候ダメージ
            DamageHelper.apply_weather_damage(climber, context.weather, context.equipment, prefix="  ")

            # 墜落処理
            return ClimbingSystem._handle_fall(
                climber, belayer, context, state, weather_mods
            )

    @staticmethod
    def _handle_fall(
        climber: Climber,
        belayer: Optional[Climber],
        context: ClimbingContext,
        state: ClimbingState,
        weather_mods: WeatherModifierCache
    ) -> PitchResult:
        """墜落処理

        Args:
            climber: 墜落したクライマー
            belayer: ビレイヤー（いない場合はNone）
            context: クライミングのコンテキスト
            state: 現在の状態
            weather_mods: 天候修正値のキャッシュ

        Returns:
            墜落処理の結果
        """
        weather_mod_jump = weather_mods.get("jump")

        if belayer:
            # ビレイヤーがいる場合
            weather_mod_belay = weather_mods.get("belay")
            weather_mod_luck = weather_mods.get("luck")

            # ビレイ判定
            belay_success, _ = SkillCheckHelper.check_and_log(
                belayer, SkillRegistry.BELAY, weather_mod_belay, prefix="    ", newline=False
            )

            if belay_success:
                # ビレイ成功: 3m分のダメージ
                fall_damage = DiceRoller.roll(BELAY_SUCCESS_DAMAGE)
                print(f" → 落下{BELAY_SUCCESS_DAMAGE} → {fall_damage}")

                # 〈跳躍〉判定で軽減
                jump_success, _, damage = SkillCheckHelper.check_with_fall_damage_reduction(
                    climber, SkillRegistry.JUMP, weather_mod_jump, fall_damage,
                    prefix="    "
                )
            else:
                # ビレイ失敗 → 幸運ロール
                print()  # 改行
                luck_success, _ = SkillCheckHelper.check_and_log(
                    climber, SkillRegistry.LUCK, weather_mod_luck, prefix="    ", newline=False
                )

                if luck_success:
                    # 中間支点で止まる
                    fall_damage = DiceRoller.roll(INTERMEDIATE_ANCHOR_DAMAGE)
                    print(f" → 中間支点停止 → 落下{INTERMEDIATE_ANCHOR_DAMAGE} → {fall_damage}")
                else:
                    # グラウンドフォール
                    dice_count = max(GROUND_FALL_BASE_DICE, state.current_pitch * GROUND_FALL_DICE_PER_PITCH)
                    fall_damage = DiceRoller.roll(f"{dice_count}D6")
                    print(f" → ★グラウンドフォール → 落下{dice_count}D6 → {fall_damage}")

                # 〈跳躍〉判定で軽減
                jump_success, _, damage = SkillCheckHelper.check_with_fall_damage_reduction(
                    climber, SkillRegistry.JUMP, weather_mod_jump, fall_damage,
                    prefix="    "
                )
        else:
            # ビレイヤーなし: 単独登攀での墜落
            dice_count = max(GROUND_FALL_BASE_DICE, state.current_pitch * GROUND_FALL_DICE_PER_PITCH)
            fall_damage = DiceRoller.roll(f"{dice_count}D6")

            print(f"    単独登攀墜落 → 落下{dice_count}D6 → {fall_damage}")

            # 〈跳躍〉判定で軽減
            jump_success, _, damage = SkillCheckHelper.check_with_fall_damage_reduction(
                climber, SkillRegistry.JUMP, weather_mod_jump, fall_damage,
                prefix="    "
            )

        # 死亡チェック
        if not climber.alive:
            context.log_event(f"★{climber.name}が墜落死", {"HP": 0})
            active_party = get_active_members(context.party)

            if not active_party:
                context.log_event("全滅", {"理由": f"{context.wall_name}での墜落"})
                return PitchResult(
                    new_state=state,
                    is_wiped_out=True
                )

        # 墜落後の停滞判断
        next_climber = get_best_climber(context.party)
        if next_climber:
            active_party = get_active_members(context.party)
            equip_bonus = context.get_skill_bonus('登攀')

            if context.should_stagnate_climbing(
                active_party, next_climber, context.weather, equip_bonus,
                context.is_great_black_wall
            ):
                print(f"\n→ 戦略的ビバーク: 墜落後、次の登攀は危険と判断（{state.current_pitch}/{context.pitch_count}ピッチ到達）")
                return PitchResult(
                    new_state=state.set_bivouac(),
                    should_continue=False
                )

        # 同じピッチをやり直す
        return PitchResult(
            new_state=state,
            should_continue=True
        )

"""アクシデントシステム"""
import random
from typing import List, Tuple, Callable, Dict, Optional
from models.climber import Climber
from models.weather import Weather, EquipmentType
from models.skill import SkillRegistry
from utils.party_utils import get_active_members
from utils.weather_cache import WeatherModifierCache
from utils.skill_check_helper import SkillCheckHelper
from utils.damage_helper import DamageHelper
from utils.dice_roller import DiceRoller
from constants import (
    DANGEROUS_HP_THRESHOLD,
    ALTITUDE_DARK_ZONE,
    DICE_D10_MAX,
    FALL_DAMAGE_PER_DISTANCE,
    CREVASSE_FALL_DAMAGE,
    ROCKFALL_DAMAGE_NORMAL,
    SLIP_FALL_DAMAGE
)


class AccidentSystem:
    """アクシデント関連の処理を管理"""

    @staticmethod
    def roll_accident() -> int:
        """アクシデント表をロール

        Returns:
            int: 1-10のアクシデント番号
        """
        return random.randint(1, 10)

    @staticmethod
    def get_accident_name(num: int, is_dark: bool) -> str:
        """アクシデント名を取得

        Args:
            num: アクシデント番号（1-10）
            is_dark: 漆黒ゾーン（ALTITUDE_DARK_ZONE以上）かどうか

        Returns:
            str: アクシデント名
        """
        if not is_dark:
            names = {
                1: "落石", 2: "高山病", 3: "滑落", 4: "クレヴァス", 5: "蜃気楼",
                6: "有毒ガス", 7: "ブロッケン現象", 8: "道迷い", 9: "雪崩", 10: "ホワイトアウト"
            }
        else:
            names = {
                1: "落石(大)", 2: "高山病", 3: "大滑落", 4: "古のものの遺跡", 5: "有毒ガス",
                6: "落石(大)", 7: "ブロッケン現象", 8: "大滑落", 9: "ショゴスの鳴き声", 10: "ホワイトアウト"
            }
        return names.get(num, "不明")

    @staticmethod
    def resolve_accident(
        accident_num: int,
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable[[str, Optional[Dict]], None],
        get_weather_modifier: Callable[[Weather, str], int]
    ) -> Tuple[bool, bool]:
        """アクシデントを解決（メインフロー）

        12種類のアクシデントを適切なハンドラーメソッドに委譲する。

        Args:
            accident_num: アクシデント番号（1-10）
            climber: 対象のクライマー（判定者）
            party: パーティメンバー全体
            altitude: 現在の標高
            equipment: 装備タイプ
            weather: 現在の天候
            log_event: ログ記録用のコールバック関数
            get_weather_modifier: 天候修正値を取得する関数

        Returns:
            Tuple[bool, bool]: (克服成功, 強制ビバーク)
        """
        # 標高ALTITUDE_DARK_ZONE以上は漆黒のアクシデント表
        is_dark_zone = altitude >= ALTITUDE_DARK_ZONE

        # 標高とアクシデント番号に応じて適切なハンドラーを呼び出す
        if accident_num == 1 or (accident_num == 6 and is_dark_zone):
            # 落石/落石(大)
            return AccidentSystem._resolve_rockfall(
                climber, party, altitude, is_dark_zone, equipment, weather, log_event, get_weather_modifier
            )
        elif accident_num == 2:
            # 高山病
            return AccidentSystem._resolve_altitude_sickness(
                climber, party, altitude, equipment, weather, log_event, get_weather_modifier
            )
        elif accident_num == 3 or (accident_num == 8 and is_dark_zone):
            # 滑落/大滑落
            return AccidentSystem._resolve_slip(
                climber, party, altitude, is_dark_zone, equipment, weather, log_event, get_weather_modifier
            )
        elif accident_num == 4:
            if is_dark_zone:
                # 古のものの遺跡
                return AccidentSystem._resolve_ancient_ruins(
                    climber, party, altitude, equipment, weather, log_event, get_weather_modifier
                )
            else:
                # クレヴァス
                return AccidentSystem._resolve_crevasse(
                    climber, party, altitude, equipment, weather, log_event, get_weather_modifier
                )
        elif accident_num == 5:
            if is_dark_zone:
                # 有毒ガス（漆黒ゾーン）
                return AccidentSystem._resolve_toxic_gas(
                    climber, party, altitude, equipment, weather, log_event, get_weather_modifier
                )
            else:
                # 蜃気楼
                return AccidentSystem._resolve_mirage(
                    climber, party, altitude, equipment, weather, log_event, get_weather_modifier
                )
        elif accident_num == 6 and not is_dark_zone:
            # 有毒ガス（通常ゾーン）
            return AccidentSystem._resolve_toxic_gas(
                climber, party, altitude, equipment, weather, log_event, get_weather_modifier
            )
        elif accident_num == 7:
            # ブロッケン現象
            return AccidentSystem._resolve_brocken(
                climber, party, altitude, equipment, weather, log_event, get_weather_modifier
            )
        elif accident_num == 8 and not is_dark_zone:
            # 道迷い
            return AccidentSystem._resolve_lost(
                climber, party, altitude, equipment, weather, log_event, get_weather_modifier
            )
        elif accident_num == 9:
            if is_dark_zone:
                # ショゴスの鳴き声
                return AccidentSystem._resolve_shoggoths_cry(
                    climber, party, altitude, equipment, weather, log_event, get_weather_modifier
                )
            else:
                # 雪崩
                return AccidentSystem._resolve_avalanche(
                    climber, party, altitude, equipment, weather, log_event, get_weather_modifier
                )
        elif accident_num == 10:
            # ホワイトアウト
            return AccidentSystem._resolve_whiteout(
                climber, party, altitude, equipment, weather, log_event, get_weather_modifier
            )

        # 不明なアクシデント番号（念のため）
        return (True, False)

    @staticmethod
    def _resolve_rockfall(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        is_dark_zone: bool,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """落石/落石(大)の処理

        - 標高7,000m未満: 1D6ダメージ
        - 標高7,000m以上: 2D6ダメージ

        Args:
            climber: 判定者
            party: パーティ全体
            altitude: 標高
            is_dark_zone: 漆黒ゾーンかどうか
            equipment: 装備タイプ
            weather: 天候
            log_event: ログ記録関数
            get_weather_modifier: 天候修正値取得関数

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = AccidentSystem.get_accident_name(1, is_dark_zone)
        damage = random.randint(2, 12) if is_dark_zone else random.randint(1, 6)

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # 1. 〈聞き耳〉または〈目星〉の大きい方で判定
        detect_skill_obj = SkillRegistry.LISTEN if climber.listen > climber.spot else SkillRegistry.SPOT
        detect_modifier = weather_mods.get(detect_skill_obj.id)
        detect_success, _ = SkillCheckHelper.check_and_log(
            climber, detect_skill_obj, detect_modifier, prefix=f"{accident_name}: "
        )

        if detect_success:
            # 発見成功 → 回避成功
            log_event(f"{accident_name}: {climber.name}が発見して回避", None)
            return (True, False)

        # 2. 〈回避〉判定
        dodge_modifier = weather_mods.get("dodge")
        dodge_success, _ = SkillCheckHelper.check_and_log(
            climber, SkillRegistry.DODGE, dodge_modifier, prefix=f"{accident_name}: "
        )

        if dodge_success:
            # 回避成功
            log_event(f"{accident_name}: {climber.name}が回避", None)
            return (True, False)

        # 3. ダメージ
        DamageHelper.apply_fixed_damage(climber, damage, f"{accident_name}: {climber.name}が被弾", log_event=log_event)
        return (True, False)

    @staticmethod
    def _resolve_altitude_sickness(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """高山病の処理

        全員がCON×(10-標高の千の位)判定、失敗者は高山病を発症。

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = AccidentSystem.get_accident_name(2, False)

        # 全員が判定
        active_party = get_active_members(party)
        altitude_factor = 10 - (altitude // 1000)

        # 動的な技能を生成（統一的な仕組みを使用）
        con_check_skill = SkillRegistry.create_dynamic_skill("con", altitude_factor)

        for member in active_party:
            success, _ = SkillCheckHelper.check_and_log(
                member, con_check_skill, 0, prefix=f"{accident_name}: "
            )
            if not success:
                member.has_altitude_sickness = True
                log_event(f"{accident_name}: {member.name}が発症", {
                    "状態": "高山病（技能-20%、キャンプ回復なし）"
                })
        return (True, False)

    @staticmethod
    def _resolve_slip(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        is_dark_zone: bool,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """滑落/大滑落の処理

        - 標高7,000m未満: 1D10m落下
        - 標高7,000m以上: 2D10m落下

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = AccidentSystem.get_accident_name(3, is_dark_zone)

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        dice = 2 if is_dark_zone else 1
        fall_distance = sum(random.randint(1, DICE_D10_MAX) for _ in range(dice))

        # STR×5判定
        weather_mod_str = weather_mods.get("str_x5")
        str_check, _ = SkillCheckHelper.check_and_log(
            climber, SkillRegistry.STR_X5, weather_mod_str, prefix=f"{accident_name}: "
        )

        if not str_check:
            # 落下ダメージ計算（FALL_DAMAGE_PER_DISTANCEごとに1D6、切り上げ）
            base_fall_damage = ((fall_distance + FALL_DAMAGE_PER_DISTANCE - 1) // FALL_DAMAGE_PER_DISTANCE) * random.randint(1, 6)

            # 〈跳躍〉判定で1D6軽減
            weather_mod_jump = weather_mods.get("jump")
            jump_success, jump_roll, actual_damage = SkillCheckHelper.check_with_fall_damage_reduction(
                climber, SkillRegistry.JUMP, weather_mod_jump, base_fall_damage,
                prefix=f"{accident_name}: "
            )

            log_event(f"{accident_name}: {climber.name}が滑落",
                     {"落下距離": f"{fall_distance}m", "ダメージ": actual_damage, "残りHP": climber.hp})
        else:
            log_event(f"{accident_name}: {climber.name}が踏みとどまった", None)

        return (True, False)

    @staticmethod
    def _resolve_crevasse(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """クレヴァスの処理（標高7,000m未満のみ）

        1. 全員〈目星〉判定
        2. 装備による分岐（Caravan/Light&Fast）
        3. 落下処理と救出処理

        Returns:
            Tuple[bool, bool]: (克服成功, 強制ビバーク)
            - 処理終了: (True, False)
            - 迂回選択: (False, True)
        """
        accident_name = "クレヴァス"
        active_party = get_active_members(party)

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # 天候ペナルティを取得（知覚系技能）
        weather_mod_spot = weather_mods.get("spot")

        # 1. 全員〈目星〉判定
        all_spot_failed = True
        for member in active_party:
            spot_success, _ = SkillCheckHelper.check_and_log(
                member, SkillRegistry.SPOT, weather_mod_spot, prefix=f"{accident_name}: "
            )
            if spot_success:
                all_spot_failed = False

        # 全員失敗なら判定者が落下
        faller = None
        if all_spot_failed:
            faller = climber
            log_event(f"{accident_name}: 全員が目星失敗 → {climber.name}が落下", None)

        # 2. 装備による分岐
        is_caravan = equipment == EquipmentType.CARAVAN
        if is_caravan:
            # 装備A（Caravan）: 梯子で渡れる → 処理終了
            if faller:
                # 落下処理は後で行う
                pass
            else:
                log_event(f"{accident_name}: Caravan装備で梯子使用 → 処理終了", None)
                return (True, False)
        else:
            # 装備B（Light&Fast）: シミュレータでは常に迂回を選択
            log_event(f"{accident_name}: Light&Fast装備 → 迂回を選択", None)
            return (False, True)  # 強制ビバーク

        # クレヴァス落下処理（装備Aで全員失敗の場合のみ）
        if faller:
            # 初回ダメージ（2D6）
            DamageHelper.apply_dice_damage(faller, CREVASSE_FALL_DAMAGE, f"{accident_name}: {faller.name}がクレヴァスに落下", log_event=log_event)

            # 救出処理
            rescue_attempt = 1
            while faller.alive:
                rescuers = [m for m in get_active_members(active_party) if m != faller]
                if not rescuers:
                    log_event(f"{accident_name}: 救出者なし → {faller.name}は脱出不能", None)
                    break

                # 救出者全員が登攀判定
                rescue_success = False
                for rescuer in rescuers:
                    climb_success, _ = SkillCheckHelper.check_and_log(
                        rescuer, SkillRegistry.CLIMB, 0, prefix=f"{accident_name}: 救出試行{rescue_attempt} - "
                    )
                    if climb_success:
                        rescue_success = True
                        break

                if rescue_success:
                    log_event(f"{accident_name}: {faller.name}の救出成功", None)
                    break
                else:
                    # 救出失敗 → 追加ダメージ
                    DamageHelper.apply_dice_damage(faller, "1D3", f"{accident_name}: 救出失敗 → {faller.name}に冷気ダメージ", log_event=log_event)
                    rescue_attempt += 1

        return (True, False)

    @staticmethod
    def _resolve_mirage(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """蜃気楼の処理（標高7,000m未満のみ）

        全員が正気度喪失 1/1D6。

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = "蜃気楼"

        from helpers.sanity_helper import SanityHelper

        # 全員が正気度喪失 1/1D6
        active_party = get_active_members(party)
        print(f"\n{accident_name}: 奇怪な都市の幻影を目撃")
        for member in active_party:
            SanityHelper.check_and_log(
                member,
                success_loss=1,
                failure_loss=(1, 6),
                loss_notation="1/1D6"
            )

        return (True, False)

    @staticmethod
    def _resolve_toxic_gas(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """有毒ガスの処理（標高に関係なく同一処理）

        選択肢:
        1. 通過する → 全員[CON×5]判定、失敗で1D4ダメージ
        2. 迂回する → 強制ビバーク

        Returns:
            Tuple[bool, bool]: (克服成功, 強制ビバーク)
            - 通過: (True, False)
            - 迂回: (False, True)
        """
        accident_name = "有毒ガス"
        active_party = get_active_members(party)

        # パーティで最もHPが低い者が危険域なら迂回
        min_hp = min(c.hp for c in active_party)
        if min_hp < DANGEROUS_HP_THRESHOLD:
            log_event(f"{accident_name}: 迂回を選択", {"理由": "耐久力が危険域"})
            return (False, True)  # 克服失敗、強制ビバーク

        # 通過を試みる - 全員が判定
        print(f"  {accident_name}: 通過を試みる")
        any_failed = False
        for member in active_party:
            con_success, _ = SkillCheckHelper.check_and_log(
                member, SkillRegistry.CON_X5, 0, prefix=f"  {accident_name}: "
            )

            if not con_success:
                damage = DiceRoller.roll("1D4")
                member.take_damage(damage)
                member.lose_sanity(damage)
                print(f"    {member.name}が毒ガスを吸引（1D4={damage}ダメージ、残HP:{member.hp}）")
                log_event(f"{accident_name}: {member.name}が毒ガス吸引",
                         {"ダメージ": damage, "残りHP": member.hp, "残り正気度": member.sanity})
                any_failed = True

        if not any_failed:
            log_event(f"{accident_name}: 全員が通過成功", None)

        return (True, False)  # 処理後は成功扱い

    @staticmethod
    def _resolve_brocken(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """ブロッケン現象の処理

        全員〈アイデア〉判定、成功者のみ正気度喪失 0/1D3。

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = "ブロッケン現象"

        from helpers.sanity_helper import SanityHelper

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # 天候ペナルティを取得（技能判定）
        weather_mod_idea = weather_mods.get("idea")

        # 全員が〈アイデア〉判定（INT×5）
        active_party = get_active_members(party)
        for member in active_party:
            idea_success, _ = SkillCheckHelper.check_and_log(
                member, SkillRegistry.IDEA, weather_mod_idea, prefix=f"{accident_name}: "
            )
            if idea_success:
                # 成功した人のみ正気度喪失 0/1D3
                print(f"  {member.name}が不自然な現象に気づく")
                SanityHelper.check_and_log(
                    member,
                    success_loss=0,
                    failure_loss=(1, 3),
                    loss_notation="0/1D3",
                    prefix="  "
                )

        return (True, False)

    @staticmethod
    def _resolve_lost(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """道迷いの処理（標高7,000m未満のみ）

        選択肢:
        1. 引き返す → 強制ビバーク
        2. 1D3耐久力消費して続行 → 再度ナビゲート判定

        Returns:
            Tuple[bool, bool]: (克服成功, 強制ビバーク)
        """
        accident_name = "道迷い"

        from utils.dice_roller import DiceRoller
        from constants import DANGEROUS_HP_THRESHOLD

        # AIによる判断：耐久力に余裕があれば続行を試みる
        if climber.hp > DANGEROUS_HP_THRESHOLD + 3:  # 1D3の最大値分の余裕
            # 選択肢2: 1D3ダメージで続行
            damage = DiceRoller.roll("1D3")
            climber.take_damage(damage)
            print(f"  {accident_name}: {climber.name}が続行を選択（1D3={damage}ダメージ、残HP:{climber.hp}）")
            log_event(f"{accident_name}: 続行を選択", {"ダメージ": damage, "残りHP": climber.hp})

            # 道迷いで続行を選択した場合、同じ人が再度ナビゲート判定
            # ここでは失敗扱いだが強制ビバークではない
            return (False, False)
        else:
            # 選択肢1: 引き返す（強制ビバーク）
            print(f"  {accident_name}: 引き返す（強制ビバーク）")
            log_event(f"{accident_name}: 引き返す", {"理由": "耐久力が不足"})
            return (False, True)

    @staticmethod
    def _resolve_avalanche(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """雪崩の処理（標高7,000m未満のみ）

        1. 全員〈聞き耳〉判定で気配察知
        2. 気配を察知できた場合、装備により回避判定
        3. 巻き込まれた者は〈幸運〉判定でダメージ決定

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = "雪崩"
        active_party = get_active_members(party)

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # 天候ペナルティを取得
        weather_mod_listen = weather_mods.get("listen")
        weather_mod_dodge = weather_mods.get("dodge")
        weather_mod_luck = weather_mods.get("luck")

        # 1. 全員〈聞き耳〉判定、1人でも成功で気配察知
        detected = False
        for member in active_party:
            listen_success, _ = SkillCheckHelper.check_and_log(
                member, SkillRegistry.LISTEN, weather_mod_listen, prefix=f"{accident_name}: "
            )
            if listen_success:
                detected = True

        # 2. 気配を察知できなかった場合、全員が雪崩に巻き込まれる
        if not detected:
            log_event(f"{accident_name}: 誰も気配を察知できず → 全員が巻き込まれる", None)
            victims = active_party
        else:
            # 3. 気配を察知していた場合、装備による分岐
            is_caravan = equipment == EquipmentType.CARAVAN
            if is_caravan:
                # 装備A: 全員〈回避〉判定
                victims = []
                for member in active_party:
                    dodge_success, _ = SkillCheckHelper.check_and_log(
                        member, SkillRegistry.DODGE, weather_mod_dodge, prefix=f"{accident_name}: "
                    )
                    if not dodge_success:
                        victims.append(member)
            else:
                # 装備B（Light&Fast）: 回避不要
                log_event(f"{accident_name}: Light&Fast装備で回避成功", None)
                victims = []

        # 4. 巻き込まれた者のダメージ判定
        for victim in victims:
            luck_success, _ = SkillCheckHelper.check_and_log(
                victim, SkillRegistry.LUCK, weather_mod_luck, prefix=f"{accident_name}: "
            )
            if luck_success:
                DamageHelper.apply_dice_damage(victim, ROCKFALL_DAMAGE_NORMAL, f"{accident_name}: {victim.name}が巻き込まれた（幸運成功）", log_event=log_event)
            else:
                DamageHelper.apply_dice_damage(victim, SLIP_FALL_DAMAGE, f"{accident_name}: {victim.name}が巻き込まれた（幸運失敗）", log_event=log_event)

        return (True, False)

    @staticmethod
    def _resolve_whiteout(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """ホワイトアウトの処理

        天候急変で完全視界不良、克服不可で強制ビバーク。

        Returns:
            Tuple[bool, bool]: (克服失敗=False, 強制ビバーク=True)
        """
        accident_name = "ホワイトアウト"
        log_event(f"{accident_name}: 強制停滞", None)

        return (False, True)  # 克服失敗、強制ビバーク

    @staticmethod
    def _resolve_ancient_ruins(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """古のものの遺跡の処理（標高7,000m以上のみ）

        全員〈アイデア〉判定、成功者は正気度喪失 1D4/1D10。

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = "古のものの遺跡"

        from helpers.sanity_helper import SanityHelper

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # 天候ペナルティを取得（技能判定）
        weather_mod_idea = weather_mods.get("idea")

        # 全員がアイデア判定、成功者は正気度喪失 1D4/1D10
        active_party = get_active_members(party)
        for member in active_party:
            idea_success, _ = SkillCheckHelper.check_and_log(
                member, SkillRegistry.IDEA, weather_mod_idea, prefix=f"{accident_name}: "
            )

            if idea_success:
                # 0/1D6の正気度喪失
                print(f"  {member.name}が太古の遺跡を認識")
                SanityHelper.check_and_log(
                    member,
                    success_loss=0,
                    failure_loss=(1, 6),
                    loss_notation="0/1D6",
                    prefix="  "
                )

        return (True, False)

    @staticmethod
    def _resolve_shoggoths_cry(
        climber: Climber,
        party: List[Climber],
        altitude: int,
        equipment: EquipmentType,
        weather: Weather,
        log_event: Callable,
        get_weather_modifier: Callable
    ) -> Tuple[bool, bool]:
        """ショゴスの鳴き声の処理（標高7,000m以上のみ）

        全員〈聞き耳〉判定、成功者は正気度喪失 1/1D4。

        Returns:
            Tuple[bool, bool]: (克服成功=True, 強制ビバーク=False)
        """
        accident_name = "ショゴスの鳴き声"

        from helpers.sanity_helper import SanityHelper

        # 天候修正値のキャッシュを作成
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)

        # 天候ペナルティを取得（知覚系技能）
        weather_mod_listen = weather_mods.get("listen")

        # 全員が聞き耳判定、成功者は正気度喪失 1/1D4
        active_party = get_active_members(party)
        for member in active_party:
            listen_success, _ = SkillCheckHelper.check_and_log(
                member, SkillRegistry.LISTEN, weather_mod_listen, prefix=f"{accident_name}: "
            )

            if listen_success:
                # 1/1D4の正気度喪失
                print(f"  {member.name}が「テケリ・リ！」を聞いた")
                SanityHelper.check_and_log(
                    member,
                    success_loss=1,
                    failure_loss=(1, 4),
                    loss_notation="1/1D4",
                    prefix="  "
                )

        return (True, False)

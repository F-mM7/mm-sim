"""シーン19: 山からの脱出システム"""
import random
from typing import List, Tuple, Optional
from models.climber import Climber
from models.skill import SkillRegistry
from utils.skill_check_helper import SkillCheckHelper
from utils.dice_roller import DiceRoller
from utils.party_utils import get_active_members
from constants import SLIP_FALL_DAMAGE, JUMP_DAMAGE_REDUCTION


class EscapeSystem:
    """山からの脱出を管理するシステム"""

    def __init__(self, simulator):
        """
        Args:
            simulator: MountainSimulator インスタンス
        """
        self.simulator = simulator

    def spot_check_loop(self, party: List[Climber]) -> Tuple[bool, int]:
        """目星判定ループ

        全員で<目星>ロール、一人でも成功すれば次へ。
        全員失敗した場合は体力抵抗判定を行い、再試行。

        Args:
            party: パーティメンバーリスト

        Returns:
            (成功したか, 体力抵抗判定回数)
        """
        physical_resistance_count = 0

        while True:
            print(f"\n--- 目星判定（試行{physical_resistance_count + 1}回目） ---")

            # 全メンバーで目星判定（脱落者は除外）
            any_success = False
            for member in party:
                if not member.alive or member.retired:
                    continue

                roll = random.randint(1, 100)
                spot_skill = member.spot
                success = roll <= spot_skill

                print(f"  {member.name}: <目星>({spot_skill}) → {roll} → {'成功' if success else '失敗'}")

                if success:
                    any_success = True

            if any_success:
                print("→ 目星判定成功！脱出ルートを発見")
                return True, physical_resistance_count

            # 全員失敗 → 体力抵抗判定
            print("→ 全員失敗。体力抵抗判定を実施")
            physical_resistance_count += 1

            all_dead = self.physical_resistance_check(party, physical_resistance_count)

            if all_dead:
                print("→ パーティ全滅")
                return False, physical_resistance_count

    def physical_resistance_check(self, party: List[Climber], attempt_count: int) -> bool:
        """体力抵抗判定

        N回目の判定は、[CON×(6-N)]で判定を行う。失敗で1D3ダメージ

        Args:
            party: パーティメンバーリスト
            attempt_count: N回目の判定

        Returns:
            全員死亡したかどうか
        """
        print(f"\n--- 体力抵抗判定（{attempt_count}回目） ---")

        # 動的な技能を生成（統一的な仕組みを使用）
        resistance_factor = max(1, 6 - attempt_count)
        con_check_skill = SkillRegistry.create_dynamic_skill("con", resistance_factor)

        all_dead = True
        for member in party:
            if not member.alive or member.retired:
                continue

            success, _ = SkillCheckHelper.check_and_log(
                member, con_check_skill, 0, prefix="  "
            )

            if success:
                all_dead = False
            else:
                damage = DiceRoller.roll("1D3")
                member.hp -= damage
                print(f"    → 失敗 → 1D3ダメージ={damage} → 残HP:{member.hp}")

                if member.hp <= 0:
                    member.alive = False
                    print(f"    → {member.name}は死亡しました")
                else:
                    all_dead = False

        return all_dead

    def calculate_base_jump_survival_rate(self, party: List[Climber]) -> float:
        """ベースジャンプの全員生還確率を計算

        Args:
            party: パーティメンバーリスト

        Returns:
            全員生還確率（0.0～1.0）
        """
        total_probability = 1.0

        for member in party:
            if not member.alive or member.retired:
                continue

            # 跳躍成功率
            p_jump_success = member.jump / 100.0
            p_jump_fail = 1.0 - p_jump_success

            # 回避成功率（跳躍成功時と失敗時で異なる）
            p_dodge_when_jump_ok = member.dodge / 100.0
            p_dodge_when_jump_fail = max(0.0, (member.dodge - 30) / 100.0)

            # 回避成功の総合確率
            p_dodge_success = (p_jump_success * p_dodge_when_jump_ok) + (p_jump_fail * p_dodge_when_jump_fail)

            if p_dodge_success >= 0.9999:
                # ほぼ確実に回避できる
                member_survival = 1.0
            else:
                # ダメージを受けるシナリオをモンテカルロシミュレーション
                p_damage_scenario = 1.0 - p_dodge_success

                # シミュレーション回数
                sim_count = 10000
                survival_count = 0

                for _ in range(sim_count):
                    # 跳躍判定
                    jump_succeeded = random.random() <= p_jump_success

                    # ダメージ計算
                    base_damage = DiceRoller.roll(SLIP_FALL_DAMAGE)
                    if jump_succeeded:
                        reduction = DiceRoller.roll(JUMP_DAMAGE_REDUCTION)
                        final_damage = base_damage - reduction
                    else:
                        final_damage = base_damage

                    final_hp = member.hp - final_damage

                    if final_hp > 2:
                        # 生還
                        survival_count += 1
                    elif final_hp > 0:
                        # HP <= 2 なら幸運判定
                        if random.randint(1, 100) <= member.luck:
                            survival_count += 1

                p_survive_damage = survival_count / sim_count
                member_survival = p_dodge_success + (p_damage_scenario * p_survive_damage)

            total_probability *= member_survival

        return total_probability

    def calculate_caving_survival_rate(self, party: List[Climber]) -> float:
        """ケイビングの全員生還確率を計算

        Args:
            party: パーティメンバーリスト

        Returns:
            全員生還確率（0.0～1.0）
        """
        # 最高ナビゲート能力者を取得（脱落者は除外）
        active_party = get_active_members(party)
        best_navigator = max(
            active_party,
            key=lambda m: m.navigate,
            default=None
        )

        if not best_navigator:
            return 0.0

        navigate_threshold = best_navigator.navigate - 30
        p_navigate_success = max(0.0, navigate_threshold / 100.0)

        if p_navigate_success <= 0.0:
            return 0.0

        # モンテカルロシミュレーション
        sim_count = 10000
        survival_count = 0

        for _ in range(sim_count):
            success_count = 0
            # メンバーの一時的なHP状態をコピー（脱落者は除外）
            active_members = get_active_members(party)
            temp_hp = {m.name: m.hp for m in active_members}
            temp_alive = {m.name: True for m in active_members}

            # 3回成功するまでループ
            while success_count < 3:
                # ナビゲート判定
                if random.random() <= p_navigate_success:
                    success_count += 1

                if success_count >= 3:
                    # 脱出成功
                    survival_count += 1
                    break

                # 耐久力消費
                all_dead = True
                for m in party:
                    if not m.alive or m.retired:
                        continue
                    if not temp_alive[m.name]:
                        continue

                    damage = random.randint(1, 3)
                    temp_hp[m.name] -= damage

                    if temp_hp[m.name] <= 0:
                        temp_alive[m.name] = False
                    else:
                        all_dead = False

                if all_dead:
                    # 全滅
                    break

        return survival_count / sim_count

    def execute_base_jump(self, party: List[Climber]) -> List[Climber]:
        """ベースジャンプ処理

        Args:
            party: パーティメンバーリスト

        Returns:
            生存者リスト
        """
        print(f"\n{'='*60}")
        print("ベースジャンプ実行")
        print(f"{'='*60}")

        # STEP 1: 全員の跳躍判定
        print("\n--- STEP 1: 跳躍判定 ---")
        jump_results = {}
        for member in party:
            if not member.alive or member.retired:
                continue

            roll = random.randint(1, 100)
            success = roll <= member.jump
            jump_results[member.name] = success

            print(f"  {member.name}: <跳躍>({member.jump}) → {roll} → {'成功' if success else '失敗'}")

        # STEP 2: 全員の回避判定
        print("\n--- STEP 2: 回避判定 ---")
        dodge_results = {}
        for member in party:
            if not member.alive or member.retired:
                continue

            jump_success = jump_results[member.name]
            dodge_threshold = member.dodge if jump_success else member.dodge - 30
            roll = random.randint(1, 100)
            success = roll <= dodge_threshold
            dodge_results[member.name] = success

            penalty_text = "" if jump_success else "（-30%ペナルティ）"
            print(f"  {member.name}: <回避>({dodge_threshold}){penalty_text} → {roll} → {'成功' if success else '失敗'}")

        # STEP 3: 落下ダメージ（回避失敗者のみ）
        print("\n--- STEP 3: 落下ダメージ ---")
        damaged_members = []
        for member in party:
            if not member.alive or member.retired:
                continue

            if dodge_results[member.name]:
                print(f"  {member.name}: 回避成功 → 無傷で生還")
                continue

            damaged_members.append(member)

            base_damage = DiceRoller.roll(SLIP_FALL_DAMAGE)
            if jump_results[member.name]:
                reduction = DiceRoller.roll(JUMP_DAMAGE_REDUCTION)
                final_damage = base_damage - reduction
                print(f"  {member.name}: {SLIP_FALL_DAMAGE}={base_damage} - {JUMP_DAMAGE_REDUCTION}={reduction} → ダメージ={final_damage}")
            else:
                final_damage = base_damage
                print(f"  {member.name}: {SLIP_FALL_DAMAGE}={base_damage} → ダメージ={final_damage}")

            member.hp -= final_damage
            print(f"    → 残HP: {member.hp}")

        # STEP 4: 遭難判定（HP<=2のメンバー）
        if damaged_members:
            print("\n--- STEP 4: 遭難判定 ---")
            for member in damaged_members:
                if not member.alive:
                    continue

                if member.hp <= 0:
                    member.alive = False
                    print(f"  {member.name}: HP 0以下 → 死亡")
                elif member.hp <= 2:
                    roll = random.randint(1, 100)
                    success = roll <= member.luck

                    if success:
                        print(f"  {member.name}: <幸運>({member.luck}) → {roll} → 成功 → 生還")
                    else:
                        member.alive = False
                        member.retired = True
                        print(f"  {member.name}: <幸運>({member.luck}) → {roll} → 失敗 → 遭難・脱落")
                else:
                    print(f"  {member.name}: HP {member.hp} → 生還")

        survivors = [m for m in party if m.alive]
        print(f"\n→ ベースジャンプ完了: 生存者{len(survivors)}名")

        return survivors

    def execute_caving(self, party: List[Climber]) -> List[Climber]:
        """ケイビング処理

        Args:
            party: パーティメンバーリスト

        Returns:
            生存者リスト
        """
        print(f"\n{'='*60}")
        print("ケイビング実行")
        print(f"{'='*60}")

        # 最高ナビゲート能力者を選出（脱落者は除外）
        active_party = get_active_members(party)
        best_navigator = max(
            active_party,
            key=lambda m: m.navigate
        )

        print(f"\nナビゲーター: {best_navigator.name}（<ナビゲート>={best_navigator.navigate}）")

        navigate_success_count = 0
        attempt_count = 0

        while navigate_success_count < 3:
            attempt_count += 1

            # STEP 1: ナビゲート判定
            print(f"\n--- 試行{attempt_count}回目: ナビゲート判定 ---")

            navigate_threshold = best_navigator.navigate - 30
            roll = random.randint(1, 100)
            success = roll <= navigate_threshold

            print(f"  {best_navigator.name}: <ナビゲート>({navigate_threshold})（-30%） → {roll} → {'成功' if success else '失敗'}")

            if success:
                navigate_success_count += 1
                print(f"  → 成功回数: {navigate_success_count}/3")

                if navigate_success_count >= 3:
                    print("\n→ ケイビング成功！全員生還")
                    break

            # STEP 2: 耐久力消費
            print(f"\n--- 試行{attempt_count}回目: 耐久力消費 ---")

            all_dead = True
            for member in party:
                if not member.alive or member.retired:
                    continue

                damage = DiceRoller.roll("1D3")
                member.hp -= damage

                print(f"  {member.name}: 1D3={damage} → 残HP: {member.hp}")

                if member.hp <= 0:
                    member.alive = False
                    print(f"    → {member.name}は死亡しました")
                else:
                    all_dead = False

            if all_dead:
                print("\n→ パーティ全滅")
                break

        survivors = [m for m in party if m.alive]
        print(f"\n→ ケイビング完了: 生存者{len(survivors)}名")

        return survivors

    def execute_escape(self, party: List[Climber]) -> List[Climber]:
        """シーン19: 山からの脱出を実行

        Args:
            party: パーティメンバーリスト

        Returns:
            生存者リスト
        """
        print(f"\n{'='*60}")
        print("シーン19: 山からの脱出")
        print(f"{'='*60}")

        # 目星判定ループ
        spot_success, resistance_count = self.spot_check_loop(party)

        if not spot_success:
            # 全員死亡
            return []

        # 生存者かつ脱落していないメンバーのみを対象に続行
        active_party = get_active_members(party)

        # 脱出方法選択
        print(f"\n{'='*60}")
        print("脱出方法選択")
        print(f"{'='*60}")

        base_jump_rate = self.calculate_base_jump_survival_rate(active_party)
        caving_rate = self.calculate_caving_survival_rate(active_party)

        print(f"\nベースジャンプ全員生還確率: {base_jump_rate:.1%}")
        print(f"ケイビング全員生還確率: {caving_rate:.1%}")

        if base_jump_rate > caving_rate:
            print("\n→ 判断: ベースジャンプを選択")
            survivors = self.execute_base_jump(active_party)
        else:
            print("\n→ 判断: ケイビングを選択")
            survivors = self.execute_caving(active_party)

        return survivors

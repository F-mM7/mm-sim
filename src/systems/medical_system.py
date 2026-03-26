"""医療システム"""
import random
from typing import List, Set, Callable
from models.climber import Climber
from models.skill import SkillRegistry
from utils.skill_check_helper import SkillCheckHelper


class MedicalSystem:
    """医療関連の処理を管理"""

    @staticmethod
    def display_party_status(active_party: List[Climber]) -> None:
        """パーティメンバーのステータスを表示

        表示内容:
        - 耐久力（現在値/最大値）
        - その日の行動の有無
        - 高山病の有無

        Args:
            active_party: 生存パーティメンバーのリスト
        """
        if not active_party:
            return

        print(f"[パーティステータス]")
        for climber in active_party:
            # 耐久力表示
            hp_status = f"{climber.hp}/{climber.max_hp}"

            # 行動フラグ
            action_status = "行動済" if climber.acted_today else "未行動"

            # 高山病フラグ
            sickness_status = " [高山病]" if climber.has_altitude_sickness else ""

            print(f"  {climber.name}: HP {hp_status} / {action_status}{sickness_status}")
        print()

    @staticmethod
    def perform_medical_actions(
        active_party: List[Climber],
        get_skill_bonus: Callable[[str], int],
        get_recovery_dice_count: Callable[[str], int]
    ) -> None:
        """停滞時の治療行動

        実施内容:
        - 高山病治療: 停滞ごとにCON判定
        - 応急手当: 〈応急手当〉判定によるHP回復
        - 医学治療: 〈医学〉判定によるHP回復

        Args:
            active_party: 生存パーティメンバーのリスト
            get_skill_bonus: 装備ボーナスを取得する関数
            get_recovery_dice_count: 回復ダイス数を取得する関数
        """
        # 治療済みフラグ（このターンで治療を行った/受けた者を記録）
        healers_used: Set[str] = set()  # 治療を行った者
        altitude_sickness_patients_treated: Set[str] = set()  # 高山病治療を受けた者

        # 1. 高山病治療（自力CON×5判定）
        for climber in active_party:
            if climber.has_altitude_sickness:
                # CON×5判定で回復
                success, _ = SkillCheckHelper.check_and_log(
                    climber, SkillRegistry.CON_X5, 0, prefix="高山病治療: ", newline=False
                )
                if success:
                    climber.has_altitude_sickness = False
                    print(" → 回復")
                else:
                    print()

        # 2. 高山病治療（他者による〈医学〉判定）
        # 〈医学〉技能が高い順に治療者を選択（行動していない者のみ）
        healers = sorted(
            [c for c in active_party if not c.acted_today],
            key=lambda c: c.medicine,
            reverse=True
        )

        for healer in healers:
            # 既に治療を行った者はスキップ
            if healer.name in healers_used:
                continue

            # 高山病患者の中で未治療の者を選択
            potential_patients = [
                p for p in active_party
                if p.has_altitude_sickness
                and p.name not in altitude_sickness_patients_treated
                and p.name != healer.name  # 自分自身は治療できない
            ]

            if not potential_patients:
                continue

            # 最初の高山病患者を治療
            patient = potential_patients[0]

            # 〈医学〉判定
            equipment_bonus = get_skill_bonus("医学")
            success, _ = SkillCheckHelper.check_and_log(
                healer, SkillRegistry.MEDICINE, equipment_bonus,
                prefix=f"高山病治療: {healer.name}→{patient.name} ", newline=False
            )

            healers_used.add(healer.name)

            if success:
                patient.has_altitude_sickness = False
                altitude_sickness_patients_treated.add(patient.name)
                print(" → 回復")
            else:
                print()

        # 3. 耐久力治療用の患者治療フラグ
        patients_treated: Set[str] = set()  # 耐久力治療を受けた者

        # 耐久力治療: max(応急手当, 医学) 技能値が高い順に治療者を選択（行動していない者のみ）
        def get_max_medical_skill(climber: Climber) -> int:
            return max(climber.first_aid, climber.medicine)

        healers = sorted(
            [c for c in active_party if not c.acted_today],
            key=get_max_medical_skill,
            reverse=True
        )

        for healer in healers:
            # 既に治療を行った者はスキップ
            if healer.name in healers_used:
                continue

            # 被治療者候補: HP割合が低い順、未治療、HP最大でない者、自分以外
            potential_patients = [
                p for p in active_party
                if p.name not in patients_treated
                and p.hp < p.max_hp
                and p.hp > 0
                and p.name != healer.name  # 自分自身は治療できない
            ]

            if not potential_patients:
                break

            # HP割合が最も低い者を治療
            patient = min(potential_patients, key=lambda p: p.hp / p.max_hp)

            # より高い技能値を選択
            if healer.first_aid >= healer.medicine:
                skill_obj = SkillRegistry.FIRST_AID
                skill_name = "応急手当"
            else:
                skill_obj = SkillRegistry.MEDICINE
                skill_name = "医学"

            # 装備ボーナスを適用
            equipment_bonus = get_skill_bonus(skill_name)

            # 判定
            success, _ = SkillCheckHelper.check_and_log(
                healer, skill_obj, equipment_bonus,
                prefix=f"{skill_name}: {healer.name}→{patient.name} ", newline=False
            )

            healers_used.add(healer.name)

            if success:
                # 回復量: 装備によってダイス数が変わる（1D3 or 2D3）
                dice_count = get_recovery_dice_count(skill_name)
                recovery = sum(random.randint(1, 3) for _ in range(dice_count))
                old_hp = patient.hp
                patient.heal(recovery)
                patients_treated.add(patient.name)
                dice_text = f"{dice_count}D3" if dice_count > 1 else "1D3"
                hp_display = f"{patient.hp}MAX" if patient.hp == patient.max_hp else str(patient.hp)
                print(f" +{recovery} [{dice_text}] (耐久力:{old_hp}→{hp_display})")
            else:
                print()

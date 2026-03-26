# フェーズ4: パーティ管理の部分分離（リスク: 中）

## ステータス
❌ **未実装**

## 目標

パーティメンバー管理を部分的に分離

## 4-1. PartyHelperクラスの作成

```python
# src/simulation/party_helper.py
from typing import List, Dict, Optional
from models.climber import Climber

class PartyHelper:
    """パーティ管理のヘルパー（MountainSimulatorから委譲）"""

    def get_active_members(self, party: List[Climber]) -> List[Climber]:
        """生存メンバー取得（既存ロジック維持）"""
        return [member for member in party if member.is_alive()]

    def get_available_members(self, party: List[Climber]) -> List[Climber]:
        """行動可能メンバー取得（生存かつ未行動）"""
        return [member for member in party
                if member.is_alive() and not member.has_acted]

    def calculate_total_skills(self, party: List[Climber]) -> Dict[str, int]:
        """スキル合計計算（既存ロジック維持）"""
        total_skills = {}
        active_members = self.get_active_members(party)

        for member in active_members:
            for skill_name, skill_value in member.skills.items():
                if skill_name not in total_skills:
                    total_skills[skill_name] = 0
                total_skills[skill_name] += skill_value

        return total_skills

    def find_best_member_for_skill(self, party: List[Climber], skill_name: str) -> Optional[Climber]:
        """特定スキルが最も高いメンバーを取得"""
        active_members = self.get_active_members(party)
        if not active_members:
            return None

        return max(active_members,
                  key=lambda m: m.skills.get(skill_name, 0))

    def reset_action_flags(self, party: List[Climber]):
        """全メンバーの行動フラグをリセット"""
        for member in party:
            if member.is_alive():
                member.has_acted = False

    def apply_damage_to_all(self, party: List[Climber], damage: int):
        """全メンバーにダメージを適用"""
        for member in self.get_active_members(party):
            member.take_damage(damage)
```

## 4-2. 段階的な移行戦略

### ヘルパーメソッドとしての実装
```python
class MountainSimulator:
    def __init__(self):
        self.party_helper = PartyHelper()
        self.party = []  # パーティ自体は保持
        # ...

    def get_active_members(self):
        # 既存メソッドを維持しつつ、ヘルパーに委譲
        return self.party_helper.get_active_members(self.party)

    # 他のパーティ関連メソッドも同様
```

## 4-3. 実装手順

1. PartyHelperクラスを作成
2. パーティ管理の共通処理を実装
3. MountainSimulatorで`self.party_helper = PartyHelper()`を初期化
4. 既存のパーティ管理メソッドからヘルパーを呼び出す
5. 重複コードを段階的に削除

## 検証方法

```bash
# 変更前の出力を保存
python3 src/main.py > output/before_phase4.txt 2>&1

# 変更後の出力を比較
python3 src/main.py > output/after_phase4.txt 2>&1
diff output/before_phase4.txt output/after_phase4.txt
```

## 成功基準

- パーティメンバーの管理が正しく動作
- スキル計算が正確
- 行動管理が適切に機能

## リスクと対策

| リスク | 対策 |
|--------|------|
| パーティ参照の不整合 | 常にMountainSimulator.partyを参照 |
| メンバー状態の不整合 | ヘルパー経由で一元管理 |
| 処理順序の変更 | 既存の処理順序を厳守 |

## 注意点

- partyリスト自体はMountainSimulatorが保持
- ヘルパーは処理のみを担当
- 既存のインターフェースを変更しない
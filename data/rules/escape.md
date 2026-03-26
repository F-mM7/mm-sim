# 山からの脱出

シーン 19 の処理を説明します

## 概要

1. 全員で<目星>ロール、一人でも成功すれば、2.へ。全員失敗した場合は、**体力抵抗判定**(後述)を行い、1.へ。
2. **ベースジャンプ**あるいは**ケイビング**を選択する。選択ロジックは後述.

---

## 詳細フロー

### メイン処理フロー

```
START: Scene 19 - 山からの脱出
│
├─→ [変数初期化]
│   ├─ spot_check_attempts = 0
│   └─ physical_resistance_count = 0
│
├─→ [LOOP: 目星チェック]
│   │
│   ├─→ [全メンバーで<目星>判定]
│   │   ├─ FOR each member in party:
│   │   │   └─ roll = 1D100
│   │   │       ├─ IF roll <= member.spot → success = True
│   │   │       └─ ELSE → continue
│   │   │
│   │   ├─ IF any member succeeded:
│   │   │   └─ BREAK LOOP → 進む [脱出方法選択]
│   │   │
│   │   └─ ELSE (全員失敗):
│   │       ├─ physical_resistance_count += 1
│   │       ├─ 実行 [体力抵抗判定] (後述)
│   │       └─ CONTINUE LOOP → [全メンバーで<目星>判定]
│   │
│
├─→ [脱出方法選択]
│   │
│   ├─→ [確率計算]
│   │   ├─ base_jump_survival_rate = calculate_base_jump_survival_rate()
│   │   └─ caving_survival_rate = calculate_caving_survival_rate()
│   │
│   ├─→ [選択判定]
│   │   ├─ IF base_jump_survival_rate > caving_survival_rate:
│   │   │   └─ 実行 [ベースジャンプ処理]
│   │   └─ ELSE:
│   │       └─ 実行 [ケイビング処理]
│   │
│
└─→ END: Scene 19 完了
```

---

## 体力抵抗判定

N 回目の判定は、[CON×(6-N)]で判定を行う。失敗で 1D3 ダメージ

```
INPUT: physical_resistance_count (N回目)

FOR each member in party:
│
├─→ [判定値計算]
│   └─ threshold = member.CON × (6 - physical_resistance_count)
│
├─→ [判定実行]
│   ├─ roll = 1D100
│   │
│   ├─ IF roll <= threshold:
│   │   └─ 成功: ダメージなし
│   │
│   └─ ELSE:
│       ├─ 失敗: damage = 1D3
│       ├─ member.current_hp -= damage
│       │
│       └─ IF member.current_hp <= 0:
│           ├─ member.status = "DEAD"
│           └─ パーティから除外

RETURN: (生存メンバー)
```

---

## ベースジャンプ

パーティメンバーそれぞれが以下の処理を行う

1. <跳躍>判定を行う
2. <回避>判定を行うが、1.で失敗していた場合は<回避>はペナルティ-30%。成功で処理終了
3. 4D6 の落下ダメージ。<跳躍>判定に成功すれば 1D6 のダメージを軽減できる
4. 耐久力が 2 以下になった場合、<幸運>判定を行い、失敗したら遭難し脱落

以上の処理をかいくぐったものは生還

### 詳細フロー

**ログ出力方式**: 各メンバーの処理は順次実行するが、ログは各STEPごとに全メンバー分をまとめて並列的に表示する

```
START: ベースジャンプ

FOR each member in party:
│
├─→ [STEP 1: 跳躍判定]
│   ├─ roll_jump = 1D100
│   ├─ jump_success = (roll_jump <= member.jump)
│   └─ ログ出力: 跳躍判定結果
│
├─→ [STEP 2: 回避判定]
│   ├─ IF jump_success:
│   │   └─ dodge_threshold = member.dodge
│   ├─ ELSE:
│   │   └─ dodge_threshold = member.dodge - 30
│   │
│   ├─ roll_dodge = 1D100
│   ├─ dodge_success = (roll_dodge <= dodge_threshold)
│   │
│   ├─ IF dodge_success:
│   │   ├─ ログ出力: 回避成功、無傷で生還
│   │   └─ CONTINUE (次のメンバーへ)
│   │
│   └─ ELSE:
│       └─ 進む [STEP 3: 落下ダメージ]
│
├─→ [STEP 3: 落下ダメージ]
│   ├─ base_damage = 4D6
│   │
│   ├─ IF jump_success:
│   │   ├─ reduction = 1D6
│   │   └─ final_damage = base_damage - reduction
│   └─ ELSE:
│       └─ final_damage = base_damage
│   │
│   ├─ member.current_hp -= final_damage
│   └─ ログ出力: ダメージ処理
│
├─→ [STEP 4: 遭難判定]
│   ├─ IF member.current_hp <= 2:
│   │   │
│   │   ├─→ [幸運判定]
│   │   │   ├─ roll_luck = 1D100
│   │   │   │
│   │   │   ├─ IF roll_luck <= member.luck:
│   │   │   │   └─ 成功: 生還
│   │   │   │
│   │   │   └─ ELSE:
│   │   │       ├─ 失敗: 遭難・脱落
│   │   │       ├─ member.status = "LOST"
│   │   │       └─ パーティから除外
│   │   │
│   │   └─ ログ出力: 幸運判定結果
│   │
│   └─ IF member.current_hp > 2:
│       └─ 生還
│
└─→ NEXT member

RETURN: (生存メンバー)
```

---

## ケイビング

パーティー全体で、以下の処理を行う

1. 最も<ナビゲート>能力が高いものが<ナビゲート>判定、ただしペナルティ-30%。3 回目の成功である場合、そこで処理終了
2. 全員が耐久力を 1D3 消費し、1.に戻る

以上の処理をかいくぐったものは生還

### 詳細フロー

```
START: ケイビング

├─→ [変数初期化]
│   ├─ navigate_success_count = 0
│   └─ caving_attempts = 0
│
├─→ [LOOP: 洞窟探索]
│   │
│   ├─→ [STEP 1: ナビゲート判定]
│   │   ├─ caving_attempts += 1
│   │   │
│   │   ├─ best_navigator = find_member_with_highest_navigate()
│   │   ├─ navigate_threshold = best_navigator.navigate - 30
│   │   │
│   │   ├─ roll = 1D100
│   │   │
│   │   ├─ IF roll <= navigate_threshold:
│   │   │   ├─ 成功: navigate_success_count += 1
│   │   │   ├─ ログ出力: ナビゲート成功
│   │   │   │
│   │   │   └─ IF navigate_success_count >= 3:
│   │   │       ├─ ログ出力: 洞窟脱出成功
│   │   │       └─ BREAK LOOP → 進む [全員生還]
│   │   │
│   │   └─ ELSE:
│   │       └─ ログ出力: ナビゲート失敗
│   │
│   ├─→ [STEP 2: 耐久力消費]
│   │   │
│   │   ├─ FOR each member in party:
│   │   │   │
│   │   │   ├─ damage = 1D3
│   │   │   ├─ member.current_hp -= damage
│   │   │   ├─ ログ出力: 耐久力消費
│   │   │   │
│   │   │   └─ IF member.current_hp <= 0:
│   │   │       ├─ member.status = "DEAD"
│   │   │       ├─ パーティから除外
│   │   │       └─ ログ出力: 死亡
│   │   │
│   │   └─ IF パーティ全滅:
│   │       ├─ ログ出力: 全員死亡
│   │       └─ BREAK LOOP → RETURN (全滅)
│   │
│   └─→ CONTINUE LOOP → [STEP 1: ナビゲート判定]
│
└─→ [全員生還]
    └─ ログ出力: ケイビング成功

RETURN: (生存メンバー)
```

---

## 選択ロジック

全員が生還できる確率を計算し、高い方を選択する。

### ベースジャンプ生還確率計算

```
FUNCTION calculate_base_jump_survival_rate():

total_survival_probability = 1.0

FOR each member in party:
│
├─→ [個人生還確率計算]
│   │
│   ├─ P_jump_success = member.jump / 100.0
│   ├─ P_jump_fail = 1 - P_jump_success
│   │
│   ├─ P_dodge_when_jump_ok = member.dodge / 100.0
│   ├─ P_dodge_when_jump_fail = max(0, (member.dodge - 30) / 100.0)
│   │
│   ├─ P_dodge_success = (P_jump_success × P_dodge_when_jump_ok) +
│   │                     (P_jump_fail × P_dodge_when_jump_fail)
│   │
│   ├─ IF P_dodge_success >= 0.9999:
│   │   └─ member_survival = 1.0
│   │
│   └─ ELSE:
│       ├─ P_damage_scenario = 1 - P_dodge_success
│       │
│       ├─→ [ダメージシナリオの生還確率]
│       │   ├─ シミュレーション: 10000回
│       │   ├─ 各試行で:
│       │   │   ├─ base_damage = 4D6
│       │   │   ├─ IF jump succeeded: damage = base_damage - 1D6
│       │   │   ├─ ELSE: damage = base_damage
│       │   │   ├─ final_hp = member.current_hp - damage
│       │   │   │
│       │   │   ├─ IF final_hp > 2:
│       │   │   │   └─ 生還カウント++
│       │   │   │
│       │   │   └─ IF final_hp <= 2 AND final_hp > 0:
│       │   │       ├─ luck_roll = 1D100
│       │   │       └─ IF luck_roll <= member.luck:
│       │   │           └─ 生還カウント++
│       │   │
│       │   └─ P_survive_damage = 生還カウント / 10000
│       │
│       └─ member_survival = P_dodge_success +
│                            (P_damage_scenario × P_survive_damage)
│
└─→ total_survival_probability *= member_survival

RETURN: total_survival_probability
```

### ケイビング生還確率計算

```
FUNCTION calculate_caving_survival_rate():

best_navigator = find_member_with_highest_navigate()
navigate_threshold = best_navigator.navigate - 30
P_navigate_success = max(0, navigate_threshold / 100.0)

IF P_navigate_success <= 0:
    RETURN: 0.0  # 成功確率0なら全員死亡確定

simulation_count = 10000
survival_count = 0

FOR i in range(simulation_count):
│
├─→ [シミュレーション実行]
│   │
│   ├─ success_count = 0
│   ├─ temp_party = copy(party)  # メンバーのHP状態をコピー
│   │
│   ├─→ [LOOP: 洞窟脱出試行]
│   │   │
│   │   ├─ WHILE success_count < 3:
│   │   │   │
│   │   │   ├─→ [ナビゲート判定]
│   │   │   │   ├─ roll = random(0, 1)
│   │   │   │   └─ IF roll <= P_navigate_success:
│   │   │   │       └─ success_count += 1
│   │   │   │
│   │   │   ├─→ [耐久力消費]
│   │   │   │   ├─ FOR each member in temp_party:
│   │   │   │   │   ├─ damage = random_int(1, 3)
│   │   │   │   │   ├─ member.temp_hp -= damage
│   │   │   │   │   │
│   │   │   │   │   └─ IF member.temp_hp <= 0:
│   │   │   │   │       └─ パーティから除外
│   │   │   │   │
│   │   │   │   └─ IF パーティ全滅:
│   │   │   │       └─ BREAK (このシミュレーション失敗)
│   │   │   │
│   │   │   └─ IF success_count >= 3:
│   │   │       ├─ survival_count += 1
│   │   │       └─ BREAK
│   │   │
│   │   └─ END WHILE
│   │
│   └─ NEXT simulation
│
└─→ RETURN: survival_count / simulation_count
```

---

## 状態遷移図

```
[Scene 19 開始]
       ↓
[目星判定ループ]
   ├─ 成功 → [脱出方法選択]
   └─ 失敗 → [体力抵抗判定] → [目星判定ループ] (再試行)
                  ↓
             [メンバー死亡?]
                  ├─ Yes → [パーティから除外]
                  └─ No  → [継続]

[脱出方法選択]
   ├─ ベースジャンプ選択 → [ベースジャンプ処理]
   │                          ├─ 各メンバー処理
   │                          │   ├─ [跳躍判定]
   │                          │   ├─ [回避判定]
   │                          │   ├─ [落下ダメージ]
   │                          │   └─ [遭難判定]
   │                          └─ [全メンバー完了]
   │
   └─ ケイビング選択 → [ケイビング処理]
                          ├─ [ナビゲート判定ループ]
                          │   ├─ 3回成功 → [脱出成功]
                          │   └─ 失敗 → [全員耐久力消費] → [再試行]
                          └─ [全滅または脱出]

[Scene 19 終了]
   └─ 生存者リスト返却
```

---

## エラーハンドリング

```
[チェック項目]

1. パーティが空の場合
   └─ エラー: "No party members available"

2. 目星判定で全員死亡した場合
   └─ シーン終了: "All party members died during spot checks"

3. ベースジャンプで全員死亡/遭難した場合
   └─ シーン終了: "All party members lost or died during base jump"

4. ケイビングで全員死亡した場合
   └─ シーン終了: "All party members died during caving"

5. スキル値が不正な場合
   └─ エラー: "Invalid skill value"

6. HP値が不正な場合
   └─ エラー: "Invalid HP value"
```

---

## ログ出力仕様

各処理ステップで以下の情報を出力:

```
[目星判定]
- メンバー名、ロール結果、成功/失敗、スキル値

[体力抵抗判定]
- メンバー名、N回目、判定値、ロール結果、ダメージ、残HP

[脱出方法選択]
- ベースジャンプ生還確率、ケイビング生還確率、選択結果

[ベースジャンプ]
- 各メンバーの各判定ステップごとの詳細

[ケイビング]
- 試行回数、ナビゲーター名、判定結果、各メンバーの耐久力消費
```

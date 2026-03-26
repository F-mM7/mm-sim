#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ファイルI/Oエラーハンドリングのテスト"""

import sys
import os
import json
import tempfile
import pytest
from pathlib import Path

# srcディレクトリをパスに追加
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import save_simulation_result
from utils.party_loader import load_party_from_file, load_full_party


class TestSaveSimulationResult:
    """save_simulation_result関数のテスト"""

    def test_save_result_success(self):
        """正常な保存のテスト"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "output", "result.json")
            result = {"test": "data", "status": "success"}

            # 保存実行
            assert save_simulation_result(result, output_path) == True

            # ファイルが存在することを確認
            assert os.path.exists(output_path)

            # 内容が正しいことを確認
            with open(output_path, 'r', encoding='utf-8') as f:
                saved_data = json.load(f)
            assert saved_data == result

    def test_save_result_creates_directory(self):
        """ディレクトリが存在しない場合の作成テスト"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 深いネストのディレクトリパス
            output_path = os.path.join(tmpdir, "a", "b", "c", "result.json")
            result = {"test": "nested"}

            # ディレクトリが存在しないことを確認
            assert not os.path.exists(os.path.dirname(output_path))

            # 保存実行（ディレクトリが自動作成されるはず）
            assert save_simulation_result(result, output_path) == True

            # ファイルとディレクトリが作成されたことを確認
            assert os.path.exists(output_path)
            assert os.path.exists(os.path.dirname(output_path))

    def test_save_result_overwrites_existing(self):
        """既存ファイルの上書きテスト"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "result.json")

            # 最初のデータを保存
            first_result = {"version": 1}
            assert save_simulation_result(first_result, output_path) == True

            # 2番目のデータで上書き
            second_result = {"version": 2}
            assert save_simulation_result(second_result, output_path) == True

            # 内容が上書きされていることを確認
            with open(output_path, 'r', encoding='utf-8') as f:
                saved_data = json.load(f)
            assert saved_data == second_result


class TestLoadPartyFromFile:
    """load_party_from_file関数のテスト"""

    def test_load_party_file_not_found(self):
        """存在しないファイルの読み込みテスト"""
        with pytest.raises(FileNotFoundError, match="パーティファイルが見つかりません"):
            load_party_from_file("non_existent_file.json")

    def test_load_party_invalid_json(self):
        """不正なJSONファイルの読み込みテスト"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json content {")
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="JSONの解析に失敗しました"):
                load_party_from_file(temp_path)
        finally:
            os.remove(temp_path)

    def test_load_party_missing_party_key(self):
        """'party'キーがないJSONファイルのテスト"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({"data": []}, f)
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="'party'キーが見つかりません"):
                load_party_from_file(temp_path)
        finally:
            os.remove(temp_path)

    def test_load_party_empty_party(self):
        """空のパーティデータのテスト"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({"party": []}, f)
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="パーティデータが空です"):
                load_party_from_file(temp_path)
        finally:
            os.remove(temp_path)

    def test_load_party_missing_required_field(self):
        """必須フィールドが不足しているデータのテスト"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            data = {
                "party": [
                    {
                        "id": 1,
                        "name": "テストキャラ",
                        # "stats"が不足
                        "skills": {},
                        "luck": 50,
                        "hp": 10,
                        "max_hp": 10,
                        "sanity": 50
                    }
                ]
            }
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="必須フィールド 'stats' が不足"):
                load_party_from_file(temp_path)
        finally:
            os.remove(temp_path)

    def test_load_party_missing_stat(self):
        """必須ステータスが不足しているデータのテスト"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            data = {
                "party": [
                    {
                        "id": 1,
                        "name": "テストキャラ",
                        "stats": {
                            "STR": 10,
                            "CON": 10,
                            # "SIZ"が不足
                            "DEX": 10,
                            "INT": 10,
                            "POW": 10
                        },
                        "skills": {},
                        "luck": 50,
                        "hp": 10,
                        "max_hp": 10,
                        "sanity": 50
                    }
                ]
            }
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="必須ステータス 'SIZ' が不足"):
                load_party_from_file(temp_path)
        finally:
            os.remove(temp_path)

    def test_load_party_valid_data(self):
        """正常なデータの読み込みテスト"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            data = {
                "party": [
                    {
                        "id": 1,
                        "name": "テストキャラ",
                        "stats": {
                            "STR": 10,
                            "CON": 12,
                            "SIZ": 11,
                            "DEX": 14,
                            "INT": 15,
                            "POW": 13,
                            "EDU": 16
                        },
                        "skills": {
                            "ナビゲート": 50,
                            "登攀": 60
                        },
                        "luck": 55,
                        "hp": 12,
                        "max_hp": 12,
                        "sanity": 65
                    }
                ]
            }
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            party = load_party_from_file(temp_path)
            assert len(party) == 1
            assert party[0].name == "テストキャラ"
            assert party[0].str == 10
            assert party[0].navigate == 50
        finally:
            os.remove(temp_path)


class TestLoadFullParty:
    """load_full_party関数のテスト"""

    def test_load_full_party_both_missing(self):
        """NPCとPC両方のファイルが存在しない場合のテスト"""
        with pytest.raises(ValueError, match="NPCもPCも読み込めませんでした"):
            load_full_party("non_existent_npc.json", "non_existent_pc.json")

    def test_load_full_party_existing_files(self):
        """既存ファイルからの読み込みテスト（実際のファイルを使用）"""
        # 実際のdata/npc.jsonとdata/pc.jsonが存在する場合のテスト
        if os.path.exists("data/npc.json") and os.path.exists("data/pc.json"):
            party = load_full_party()
            assert len(party) > 0
            # 少なくとも1人のキャラクターが読み込まれることを確認


if __name__ == "__main__":
    # pytestがインストールされている場合はpytestで実行
    # そうでない場合は簡易テストを実行
    try:
        pytest.main([__file__, "-v"])
    except ImportError:
        print("pytestがインストールされていないため、簡易テストを実行します")

        # 簡易テスト
        print("\n=== 簡易テスト実行 ===\n")

        # 1. save_simulation_result のテスト
        print("1. save_simulation_result テスト...")
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_result.json")
            result = {"test": "data"}
            if save_simulation_result(result, output_path):
                print("   ✅ 保存成功")
            else:
                print("   ❌ 保存失敗")

        # 2. 実際のファイル読み込みテスト
        print("\n2. load_full_party テスト...")
        try:
            party = load_full_party()
            print(f"   ✅ パーティ読み込み成功: {len(party)}人")
        except Exception as e:
            print(f"   ❌ パーティ読み込み失敗: {e}")

        print("\n=== テスト完了 ===")
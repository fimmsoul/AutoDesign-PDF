"""
스타일 타입 데이터베이스 (Style Type Database)
AutoDesign PDF 프로젝트

분류된 레퍼런스 타입 정보를 관리하고
타입별 스타일 가이드를 제공
"""

import os
import json
from pathlib import Path


# 타입 통합 매핑 (한/영 동일 스타일 통합)
TYPE_MAPPING = {
    "미니멀": "Minimal",
    "Minimal": "Minimal",
    "미니멀리즘": "Minimal",
    "스위스": "Swiss",
    "Swiss": "Swiss",
    "Swiss Style": "Swiss",
    "모던": "Modern",
    "Modern": "Modern",
    "기업용": "Corporate",
    "Corporate": "Corporate",
    "클래식": "Classic",
    "Classical": "Classic",
    "Classic": "Classic",
    "크리에이티브": "Creative",
    "Creative": "Creative",
}


def load_reference_types(json_path: str = "output/reference_types.json") -> dict:
    """저장된 타입 분류 결과 로드"""
    if not os.path.exists(json_path):
        return None
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_unified_types(json_path: str = "output/reference_types.json") -> dict:
    """
    통합된 타입 목록 반환 (한/영 중복 제거)
    """
    data = load_reference_types(json_path)
    if not data:
        return None
    
    unified = {}
    
    for type_key, info in data.get("types", {}).items():
        original_name = info["name"]
        unified_name = TYPE_MAPPING.get(original_name, original_name)
        
        if unified_name not in unified:
            unified[unified_name] = {
                "name": unified_name,
                "count": 0,
                "color_tones": [],
                "layout_types": [],
                "use_cases": [],
                "keywords": [],
                "files": []
            }
        
        # 정보 병합
        unified[unified_name]["count"] += info["count"]
        unified[unified_name]["color_tones"].append(info.get("color_tone", ""))
        unified[unified_name]["layout_types"].append(info.get("layout_type", ""))
        unified[unified_name]["use_cases"].append(info.get("use_case", ""))
        unified[unified_name]["keywords"].extend(info.get("keywords", []))
        unified[unified_name]["files"].extend(info.get("files", []))
    
    # 정리
    for name, info in unified.items():
        # 가장 많이 나온 값으로 대표값 설정
        def most_common(lst):
            lst = [x for x in lst if x]
            return max(set(lst), key=lst.count) if lst else "N/A"
        
        info["color_tone"] = most_common(info["color_tones"])
        info["layout_type"] = most_common(info["layout_types"])
        info["use_case"] = most_common(info["use_cases"])
        info["keywords"] = list(set(info["keywords"]))[:8]
        
        del info["color_tones"]
        del info["layout_types"]
        del info["use_cases"]
    
    return unified


def get_style_guide_for_type(type_name: str, json_path: str = "output/reference_types.json") -> dict:
    """
    특정 타입의 스타일 가이드 반환
    
    Args:
        type_name: 타입 이름 (Minimal, Swiss, Modern 등)
        
    Returns:
        dict: 스타일 가이드 정보
    """
    unified = get_unified_types(json_path)
    if not unified:
        return None
    
    # 타입 이름 정규화
    normalized = TYPE_MAPPING.get(type_name, type_name)
    
    # 대소문자 무시 검색
    for name, info in unified.items():
        if name.lower() == normalized.lower():
            return info
    
    return None


def list_available_types(json_path: str = "output/reference_types.json") -> list:
    """사용 가능한 타입 목록 반환"""
    unified = get_unified_types(json_path)
    if not unified:
        return []
    
    return sorted(unified.keys(), key=lambda x: -unified[x]["count"])


def print_type_summary():
    """타입 요약 출력"""
    unified = get_unified_types()
    if not unified:
        print("❌ 분류 결과가 없습니다. 먼저 reference_classifier.py를 실행하세요.")
        return
    
    print("\n📊 사용 가능한 스타일 타입:")
    print("-" * 50)
    
    for name, info in sorted(unified.items(), key=lambda x: -x[1]["count"]):
        print(f"\n  📁 {name} ({info['count']}장)")
        print(f"     색조: {info['color_tone']}")
        print(f"     레이아웃: {info['layout_type']}")
        print(f"     용도: {info['use_case']}")
        print(f"     키워드: {', '.join(info['keywords'][:4])}")


# 테스트
if __name__ == "__main__":
    print_type_summary()

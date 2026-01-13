"""
레퍼런스 자동 분류기 (Reference Classifier)
AutoDesign PDF 프로젝트

레퍼런스 이미지들을 AI가 자동으로 분석하여
유사한 스타일끼리 그룹화 (클러스터링)
"""

import os
import json
import base64
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


def get_image_files(folder_path: str) -> list:
    """폴더에서 이미지 파일 목록 가져오기"""
    image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
    folder = Path(folder_path)
    
    image_files = []
    for file in folder.iterdir():
        if file.suffix.lower() in image_extensions:
            image_files.append(str(file))
    
    return sorted(image_files)


def analyze_single_image(client: genai.Client, image_path: str) -> dict:
    """단일 이미지의 스타일 특성 분석"""
    
    with open(image_path, "rb") as f:
        image_data = f.read()
    
    # MIME 타입 결정
    ext = Path(image_path).suffix.lower()
    mime_types = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}
    mime_type = mime_types.get(ext, 'image/jpeg')
    
    prompt = """이 디자인 이미지를 분석하여 다음 정보를 JSON으로 반환해주세요:

{
    "style_category": "이 디자인의 주요 스타일 카테고리 (예: 미니멀, 스위스, 모던, 클래식, 화려함, 기업용, 크리에이티브 등)",
    "color_tone": "전체적인 색조 (예: 모노톤, 파스텔, 비비드, 다크, 라이트, 뉴트럴)",
    "layout_type": "레이아웃 유형 (예: 그리드, 자유형, 대칭, 비대칭, 단일컬럼, 다중컬럼)",
    "use_case": "추천 용도 (예: 포스터, 제안서, 이력서, 브로셔, 프레젠테이션, 명함)",
    "keywords": ["특징 키워드1", "특징 키워드2", "특징 키워드3"]
}

JSON만 반환하세요."""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=[
                types.Part.from_bytes(data=image_data, mime_type=mime_type),
                prompt
            ]
        )
        
        response_text = response.text.strip()
        
        # JSON 추출
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]
        
        return json.loads(response_text)
        
    except Exception as e:
        return {"error": str(e), "style_category": "분석실패"}


def classify_references(folder_path: str) -> dict:
    """
    레퍼런스 폴더의 모든 이미지를 분석하고 타입별로 분류
    
    Returns:
        dict: 분류 결과
    """
    print("=" * 60)
    print("🗂️  레퍼런스 자동 분류기 (Reference Classifier)")
    print("=" * 60)
    
    # 이미지 파일 목록
    image_files = get_image_files(folder_path)
    total = len(image_files)
    
    print(f"\n📁 폴더: {folder_path}")
    print(f"📊 발견된 이미지: {total}장")
    
    if total == 0:
        print("❌ 이미지 파일이 없습니다.")
        return None
    
    # API 클라이언트
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    # 모든 이미지 분석
    print("\n📌 이미지 분석 중...")
    analyses = []
    
    for i, image_path in enumerate(image_files):
        filename = Path(image_path).name
        print(f"   [{i+1}/{total}] {filename[:40]}...")
        
        analysis = analyze_single_image(client, image_path)
        analysis["file_path"] = image_path
        analysis["file_name"] = filename
        analyses.append(analysis)
    
    print("\n✅ 개별 분석 완료!")
    
    # 스타일 카테고리별로 그룹화
    print("\n📌 타입별 분류 중...")
    
    categories = {}
    for item in analyses:
        category = item.get("style_category", "기타")
        if category not in categories:
            categories[category] = []
        categories[category].append(item)
    
    # 결과 정리
    result = {
        "total_images": total,
        "total_types": len(categories),
        "types": {}
    }
    
    print(f"\n🎯 총 {len(categories)}개 타입으로 분류됨:\n")
    
    for i, (category, items) in enumerate(sorted(categories.items(), key=lambda x: -len(x[1]))):
        type_key = f"Type{chr(65+i)}"  # TypeA, TypeB, TypeC...
        
        # 해당 타입의 대표 특성 추출
        color_tones = [item.get("color_tone", "") for item in items]
        layout_types = [item.get("layout_type", "") for item in items]
        use_cases = [item.get("use_case", "") for item in items]
        all_keywords = []
        for item in items:
            all_keywords.extend(item.get("keywords", []))
        
        # 가장 많이 나온 값 찾기
        def most_common(lst):
            return max(set(lst), key=lst.count) if lst else "N/A"
        
        result["types"][type_key] = {
            "name": category,
            "count": len(items),
            "color_tone": most_common(color_tones),
            "layout_type": most_common(layout_types),
            "use_case": most_common(use_cases),
            "keywords": list(set(all_keywords))[:5],
            "files": [item["file_name"] for item in items]
        }
        
        print(f"   {type_key}: {category}")
        print(f"      • 이미지 수: {len(items)}장")
        print(f"      • 색조: {most_common(color_tones)}")
        print(f"      • 용도: {most_common(use_cases)}")
        print()
    
    return result


def save_classification(result: dict, output_path: str = "output/reference_types.json"):
    """분류 결과 저장"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n💾 분류 결과 저장됨: {output_path}")


def print_summary(result: dict):
    """분류 결과 요약 출력"""
    print("\n" + "=" * 60)
    print("📊 분류 결과 요약")
    print("=" * 60)
    print(f"\n총 이미지: {result['total_images']}장")
    print(f"분류된 타입: {result['total_types']}개\n")
    
    print("┌" + "─" * 58 + "┐")
    print(f"│ {'타입':<8} {'스타일명':<20} {'개수':>6} {'주요용도':<18} │")
    print("├" + "─" * 58 + "┤")
    
    for type_key, info in result["types"].items():
        name = info["name"][:18]
        count = info["count"]
        use_case = info["use_case"][:16]
        print(f"│ {type_key:<8} {name:<20} {count:>4}장 {use_case:<18} │")
    
    print("└" + "─" * 58 + "┘")
    
    print("\n💡 사용법:")
    print('   python main.py --type TypeA --content "내용..."')


# 실행
if __name__ == "__main__":
    import sys
    
    # 기본 폴더 또는 인자로 받은 폴더
    if len(sys.argv) > 1:
        folder = sys.argv[1]
    else:
        folder = "/Users/davidkym/Desktop/Designer/Reference Data"
    
    # 분류 실행
    result = classify_references(folder)
    
    if result:
        save_classification(result)
        print_summary(result)
        
        print("\n" + "=" * 60)
        print("✅ 레퍼런스 분류 완료!")
        print("=" * 60)

"""
스타일 분석기 (Style Analyzer)
AutoDesign PDF 프로젝트 - Step 3

레퍼런스 이미지에서 다음을 추출:
1. 주요 색상 팔레트 (K-Means 클러스터링)
2. 레이아웃 구조 분석 (AI 기반)
3. 디자인 스타일 특성 (AI 기반)
"""

import os
import json
import cv2
import numpy as np
from sklearn.cluster import KMeans
from PIL import Image
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


def rgb_to_hex(rgb):
    """RGB를 HEX 색상 코드로 변환"""
    return '#{:02x}{:02x}{:02x}'.format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def extract_color_palette(image_path: str, n_colors: int = 5) -> list:
    """
    이미지에서 주요 색상 팔레트 추출 (K-Means 클러스터링)
    
    Returns:
        list: [{"hex": "#RRGGBB", "rgb": [R, G, B], "percentage": 0.XX}, ...]
    """
    # 이미지 로드
    image = cv2.imread(image_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # 이미지 크기 축소 (성능 향상)
    image = cv2.resize(image, (150, 150))
    
    # 2D 배열로 변환
    pixels = image.reshape(-1, 3)
    
    # K-Means 클러스터링
    kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
    kmeans.fit(pixels)
    
    # 각 클러스터 중심(색상)과 비율 계산
    colors = kmeans.cluster_centers_
    labels = kmeans.labels_
    
    # 각 색상의 비율 계산
    unique, counts = np.unique(labels, return_counts=True)
    percentages = counts / len(labels)
    
    # 비율 순으로 정렬
    sorted_indices = np.argsort(-percentages)
    
    palette = []
    for idx in sorted_indices:
        color = colors[idx]
        palette.append({
            "hex": rgb_to_hex(color),
            "rgb": [int(color[0]), int(color[1]), int(color[2])],
            "percentage": round(float(percentages[idx]), 3)
        })
    
    return palette


def analyze_design_style(image_path: str, client: genai.Client) -> dict:
    """
    AI를 사용하여 디자인 스타일 분석
    
    Returns:
        dict: 디자인 스타일 분석 결과
    """
    # 이미지 로드
    with open(image_path, "rb") as f:
        image_data = f.read()
    
    # MIME 타입 결정
    ext = os.path.splitext(image_path)[1].lower()
    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp',
    }
    mime_type = mime_types.get(ext, 'image/jpeg')
    
    # 분석 프롬프트
    analysis_prompt = """이 디자인 이미지를 분석하여 다음 정보를 JSON 형식으로 추출해주세요:

{
    "design_style": "모던/클래식/미니멀/화려함 등 전체적인 디자인 스타일",
    "mood": "전문적/친근한/고급스러운/활기찬 등 분위기",
    "typography": {
        "heading_style": "헤딩 폰트 스타일 (굵기, 크기 특성)",
        "body_style": "본문 폰트 스타일",
        "recommended_fonts": ["추천 폰트 1", "추천 폰트 2"]
    },
    "layout": {
        "structure": "단일 컬럼/다중 컬럼/그리드 등 레이아웃 구조",
        "alignment": "중앙정렬/좌측정렬/우측정렬",
        "spacing": "여백이 넓음/보통/좁음",
        "sections": ["섹션1 설명", "섹션2 설명"]
    },
    "visual_elements": {
        "has_images": true/false,
        "has_icons": true/false,
        "has_shapes": true/false,
        "background_type": "단색/그라데이션/이미지/패턴"
    },
    "key_features": ["특징1", "특징2", "특징3"]
}

JSON만 반환하고, 다른 설명은 포함하지 마세요."""

    # AI 분석 요청
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            types.Part.from_bytes(data=image_data, mime_type=mime_type),
            analysis_prompt
        ]
    )
    
    # JSON 파싱
    response_text = response.text.strip()
    
    # JSON 블록 추출 (```json ... ``` 형식 처리)
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        response_text = response_text.split("```")[1].split("```")[0]
    
    try:
        style_analysis = json.loads(response_text)
    except json.JSONDecodeError:
        style_analysis = {"raw_response": response_text, "error": "JSON 파싱 실패"}
    
    return style_analysis


def analyze_reference_image(image_path: str) -> dict:
    """
    레퍼런스 이미지 종합 분석
    
    Args:
        image_path: 분석할 이미지 경로
        
    Returns:
        dict: 종합 스타일 분석 결과
    """
    print("=" * 60)
    print("🎨 스타일 분석기 (Style Analyzer)")
    print("=" * 60)
    print(f"\n📁 분석 대상: {image_path}")
    
    # 파일 존재 확인
    if not os.path.exists(image_path):
        print(f"❌ 파일을 찾을 수 없습니다: {image_path}")
        return None
    
    # 1. 색상 팔레트 추출
    print("\n📌 [1/2] 색상 팔레트 추출 중...")
    color_palette = extract_color_palette(image_path, n_colors=5)
    print(f"   ✅ {len(color_palette)}개 주요 색상 추출 완료")
    for i, color in enumerate(color_palette):
        print(f"      {i+1}. {color['hex']} ({color['percentage']*100:.1f}%)")
    
    # 2. AI 기반 디자인 스타일 분석
    print("\n📌 [2/2] AI 디자인 스타일 분석 중...")
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    try:
        style_analysis = analyze_design_style(image_path, client)
        print("   ✅ 스타일 분석 완료")
    except Exception as e:
        print(f"   ❌ 스타일 분석 실패: {e}")
        style_analysis = {}
    
    # 종합 결과
    result = {
        "source_image": image_path,
        "color_palette": color_palette,
        "style_analysis": style_analysis
    }
    
    print("\n" + "=" * 60)
    print("✅ 스타일 분석 완료!")
    print("=" * 60)
    
    return result


def save_style_json(analysis_result: dict, output_path: str = "output/style_analysis.json"):
    """분석 결과를 JSON 파일로 저장"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(analysis_result, f, ensure_ascii=False, indent=2)
    print(f"\n💾 분석 결과 저장됨: {output_path}")


# 테스트 실행
if __name__ == "__main__":
    # 방금 생성한 테스트 이미지로 분석 테스트
    test_image = "output/test_gemini3_pro_image.png"
    
    if os.path.exists(test_image):
        result = analyze_reference_image(test_image)
        if result:
            save_style_json(result)
            
            # 결과 미리보기
            print("\n📊 분석 결과 요약:")
            print(f"   • 디자인 스타일: {result['style_analysis'].get('design_style', 'N/A')}")
            print(f"   • 분위기: {result['style_analysis'].get('mood', 'N/A')}")
            print(f"   • 레이아웃: {result['style_analysis'].get('layout', {}).get('structure', 'N/A')}")
    else:
        print(f"❌ 테스트 이미지가 없습니다. 먼저 test_nano_banana.py를 실행하세요.")

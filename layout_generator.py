"""
레이아웃 생성기 (Layout Generator) v2
AutoDesign PDF 프로젝트

실제 레퍼런스 이미지를 AI에게 보여주고
그 스타일대로 HTML/CSS 디자인 생성
"""

import os
import json
import random
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# 레퍼런스 폴더 경로
REFERENCE_FOLDER = "/Users/davidkym/Desktop/Designer/Reference Data"


def get_reference_images_for_type(type_name: str, count: int = 3) -> list:
    """
    특정 타입의 레퍼런스 이미지 경로 반환
    
    Args:
        type_name: 타입명 (Minimal, Swiss 등)
        count: 가져올 이미지 수
        
    Returns:
        list: 이미지 파일 경로 리스트
    """
    # 분류 결과 로드
    types_json = "output/reference_types.json"
    if not os.path.exists(types_json):
        return []
    
    with open(types_json, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # 타입 매핑 (한/영 통합)
    type_mapping = {
        "Minimal": ["미니멀", "Minimal"],
        "Swiss": ["스위스", "Swiss"],
        "Corporate": ["기업용", "Corporate"],
        "Modern": ["모던", "Modern"],
        "Classic": ["클래식", "Classical", "Classic"]
    }
    
    target_names = type_mapping.get(type_name, [type_name])
    
    # 해당 타입의 파일들 수집
    all_files = []
    for type_key, info in data.get("types", {}).items():
        if info["name"] in target_names:
            all_files.extend(info.get("files", []))
    
    # 랜덤하게 선택
    if len(all_files) > count:
        selected = random.sample(all_files, count)
    else:
        selected = all_files[:count]
    
    # 전체 경로로 변환
    return [os.path.join(REFERENCE_FOLDER, f) for f in selected if os.path.exists(os.path.join(REFERENCE_FOLDER, f))]


def load_image_as_part(image_path: str) -> types.Part:
    """이미지를 Gemini API Part로 변환"""
    with open(image_path, "rb") as f:
        image_data = f.read()
    
    ext = Path(image_path).suffix.lower()
    mime_types = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}
    mime_type = mime_types.get(ext, 'image/jpeg')
    
    return types.Part.from_bytes(data=image_data, mime_type=mime_type)


def generate_layout_html(content: dict, style: dict, type_name: str = None) -> str:
    """
    레퍼런스 이미지 기반으로 HTML/CSS 레이아웃 생성
    
    Args:
        content: 콘텐츠 딕셔너리
        style: 스타일 분석 결과
        type_name: 스타일 타입명 (레퍼런스 이미지 선택용)
        
    Returns:
        str: 생성된 HTML 코드
    """
    print("=" * 60)
    print("📐 레이아웃 생성기 (Layout Generator) v2")
    print("=" * 60)
    
    # API 클라이언트 초기화
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    # 레퍼런스 이미지 가져오기
    reference_images = []
    if type_name:
        ref_paths = get_reference_images_for_type(type_name, count=3)
        print(f"\n📌 레퍼런스 이미지 {len(ref_paths)}장 로드:")
        for path in ref_paths:
            print(f"   • {Path(path).name}")
            try:
                reference_images.append(load_image_as_part(path))
            except Exception as e:
                print(f"     ⚠️ 로드 실패: {e}")
    
    # 스타일 정보 추출
    style_analysis = style.get("style_analysis", {})
    color_palette = style.get("color_palette", [])
    
    # 프롬프트 구성
    prompt = f"""당신은 전문 웹 디자이너입니다.

위에 보여드린 레퍼런스 이미지들의 디자인 스타일을 **정확히 따라서** HTML/CSS 문서를 만들어주세요.

## 반드시 레퍼런스에서 따라야 할 요소:
- 레이아웃 구조 (그리드, 여백, 정렬 방식)
- 타이포그래피 스타일 (폰트 크기 비율, 굵기, 간격)
- 색상 사용 방식 (배경색, 텍스트색, 강조색)
- 전체적인 분위기와 톤

## 적용할 콘텐츠:
- 제목: {content.get('title', '')}
- 부제목: {content.get('subtitle', '')}
- 본문: {content.get('body', '')}
- 하단: {content.get('footer', '')}

## 추가 스타일 가이드:
- 디자인 스타일: {style_analysis.get('design_style', type_name or 'Minimal')}
- 색상 팔레트: {[c.get('hex') for c in color_palette[:4]] if color_palette else ['#000000', '#ffffff', '#333333']}

## 기술 요구사항:
1. 완전한 HTML 문서 (<!DOCTYPE html> 포함)
2. A4 비율 (210mm x 297mm) 레이아웃
3. 모든 CSS는 <style> 태그 내에 인라인으로
4. Google Fonts 사용 가능
5. 인쇄에 적합한 깔끔한 디자인

**중요**: 레퍼런스 이미지의 디자인을 최대한 비슷하게 재현해주세요!

HTML 코드만 반환하세요.
"""

    print("\n📌 AI가 레퍼런스 스타일로 레이아웃을 생성하고 있습니다...")
    
    try:
        # 레퍼런스 이미지 + 프롬프트 전송
        contents = reference_images + [prompt]
        
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=contents
        )
        
        html_code = response.text.strip()
        
        # HTML 블록 추출
        if "```html" in html_code:
            html_code = html_code.split("```html")[1].split("```")[0]
        elif "```" in html_code:
            html_code = html_code.split("```")[1].split("```")[0]
        
        print("   ✅ 레이아웃 생성 완료!")
        return html_code.strip()
        
    except Exception as e:
        print(f"   ❌ 레이아웃 생성 실패: {e}")
        return None


def save_layout_html(html_code: str, output_path: str = "output/design_layout.html"):
    """생성된 HTML을 파일로 저장"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_code)
    print(f"\n💾 HTML 저장됨: {output_path}")
    return output_path


def create_design_from_content(content: dict, style_json_path: str = "output/style_analysis.json", type_name: str = None) -> str:
    """
    콘텐츠와 스타일을 기반으로 디자인 생성 (메인 함수)
    """
    # 스타일 로드
    if os.path.exists(style_json_path):
        with open(style_json_path, "r", encoding="utf-8") as f:
            style = json.load(f)
    else:
        style = {
            "color_palette": [{"hex": "#000000"}, {"hex": "#ffffff"}, {"hex": "#333333"}],
            "style_analysis": {"design_style": type_name or "Minimal"}
        }
    
    # HTML 생성 (레퍼런스 이미지 기반)
    html_code = generate_layout_html(content, style, type_name)
    
    if html_code:
        output_path = save_layout_html(html_code)
        print("\n" + "=" * 60)
        print("✅ 디자인 레이아웃 생성 완료!")
        print(f"   브라우저에서 확인: file://{os.path.abspath(output_path)}")
        print("=" * 60)
        return output_path
    
    return None


# 테스트 실행
if __name__ == "__main__":
    sample_content = {
        "title": "2026년 사업 제안서",
        "subtitle": "AI 기반 디자인 자동화",
        "body": "AutoDesign은 혁신적인 AI 기술로 PDF 디자인을 자동화합니다.",
        "footer": "AutoDesign | 2026"
    }
    
    result = create_design_from_content(sample_content, type_name="Minimal")

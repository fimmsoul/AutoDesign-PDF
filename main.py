"""
AutoDesign PDF - 전체 파이프라인
AI 기반 PDF 디자인 자동 생성 시스템

사용법:
    python main.py --type Swiss --demo        # 스위스 스타일로 데모
    python main.py --type Minimal             # 미니멀 스타일로 대화형 모드
    python main.py --list-types               # 사용 가능한 타입 목록 보기
"""

import os
import json
import argparse
from dotenv import load_dotenv

# 모듈 임포트
from style_analyzer import analyze_reference_image, save_style_json
from layout_generator import generate_layout_html, save_layout_html
from pdf_renderer import render_html_to_pdf
from style_database import get_style_guide_for_type, list_available_types, get_unified_types

load_dotenv()


def print_banner():
    """배너 출력"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║     █████╗ ██╗   ██╗████████╗ ██████╗                        ║
║    ██╔══██╗██║   ██║╚══██╔══╝██╔═══██╗                       ║
║    ███████║██║   ██║   ██║   ██║   ██║                       ║
║    ██╔══██║██║   ██║   ██║   ██║   ██║                       ║
║    ██║  ██║╚██████╔╝   ██║   ╚██████╔╝                       ║
║    ╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝                        ║
║                                                               ║
║    ██████╗ ███████╗███████╗██╗ ██████╗ ███╗   ██╗            ║
║    ██╔══██╗██╔════╝██╔════╝██║██╔════╝ ████╗  ██║            ║
║    ██║  ██║█████╗  ███████╗██║██║  ███╗██╔██╗ ██║            ║
║    ██║  ██║██╔══╝  ╚════██║██║██║   ██║██║╚██╗██║            ║
║    ██████╔╝███████╗███████║██║╚██████╔╝██║ ╚████║            ║
║    ╚═════╝ ╚══════╝╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝            ║
║                                                               ║
║              AI 기반 PDF 디자인 자동 생성기                      ║
║                     Powered by Nano Banana                    ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)


def print_available_types():
    """사용 가능한 스타일 타입 목록 출력"""
    types = get_unified_types()
    if not types:
        print("❌ 분류 결과가 없습니다. 먼저 reference_classifier.py를 실행하세요.")
        return
    
    print("\n📊 사용 가능한 스타일 타입:")
    print("=" * 50)
    
    for name, info in sorted(types.items(), key=lambda x: -x[1]["count"]):
        print(f"\n  🎨 {name} ({info['count']}장)")
        print(f"     색조: {info['color_tone']}")
        print(f"     레이아웃: {info['layout_type']}")
        print(f"     용도: {info['use_case']}")
    
    print("\n" + "=" * 50)
    print("💡 사용법: python main.py --type [타입명] --demo")


def create_style_from_type(type_name: str) -> dict:
    """
    타입명으로부터 스타일 가이드 생성
    """
    type_info = get_style_guide_for_type(type_name)
    
    if not type_info:
        print(f"⚠️ 타입 '{type_name}'을 찾을 수 없습니다. 기본 스타일을 사용합니다.")
        type_info = {
            "name": "Default",
            "color_tone": "모노톤",
            "layout_type": "Grid",
            "use_case": "제안서",
            "keywords": []
        }
    
    # 타입 정보를 스타일 가이드 형식으로 변환
    style = {
        "color_palette": get_color_palette_for_type(type_name),
        "style_analysis": {
            "design_style": type_info["name"],
            "mood": "전문적" if type_info.get("use_case") in ["제안서", "Brochure"] else "크리에이티브",
            "layout": {
                "structure": type_info.get("layout_type", "Grid"),
                "alignment": "중앙정렬"
            },
            "typography": {
                "heading_style": "굵은 산세리프" if type_info["name"] in ["Swiss", "Minimal"] else "세리프",
                "body_style": "가독성 높은 본문체"
            },
            "keywords": type_info.get("keywords", [])
        }
    }
    
    return style


def get_color_palette_for_type(type_name: str) -> list:
    """타입별 색상 팔레트 반환"""
    palettes = {
        "Swiss": [
            {"hex": "#000000", "rgb": [0, 0, 0]},
            {"hex": "#ffffff", "rgb": [255, 255, 255]},
            {"hex": "#ff0000", "rgb": [255, 0, 0]},
            {"hex": "#333333", "rgb": [51, 51, 51]},
            {"hex": "#e0e0e0", "rgb": [224, 224, 224]},
        ],
        "Minimal": [
            {"hex": "#1a1a1a", "rgb": [26, 26, 26]},
            {"hex": "#f5f5f5", "rgb": [245, 245, 245]},
            {"hex": "#888888", "rgb": [136, 136, 136]},
            {"hex": "#ffffff", "rgb": [255, 255, 255]},
            {"hex": "#cccccc", "rgb": [204, 204, 204]},
        ],
        "Corporate": [
            {"hex": "#1a365d", "rgb": [26, 54, 93]},
            {"hex": "#2b6cb0", "rgb": [43, 108, 176]},
            {"hex": "#e2e8f0", "rgb": [226, 232, 240]},
            {"hex": "#1a202c", "rgb": [26, 32, 44]},
            {"hex": "#ffffff", "rgb": [255, 255, 255]},
        ],
        "Modern": [
            {"hex": "#2d3748", "rgb": [45, 55, 72]},
            {"hex": "#4a5568", "rgb": [74, 85, 104]},
            {"hex": "#edf2f7", "rgb": [237, 242, 247]},
            {"hex": "#1a202c", "rgb": [26, 32, 44]},
            {"hex": "#a0aec0", "rgb": [160, 174, 192]},
        ],
    }
    return palettes.get(type_name, palettes["Minimal"])


def run_pipeline(
    style_type: str = None,
    reference_image: str = None,
    content: dict = None,
    output_name: str = "autodesign_output"
) -> str:
    """
    전체 파이프라인 실행
    
    Args:
        style_type: 스타일 타입 (Minimal, Swiss, Corporate 등)
        reference_image: 레퍼런스 디자인 이미지 경로
        content: 콘텐츠 딕셔너리
        output_name: 출력 파일명 (확장자 제외)
        
    Returns:
        str: 생성된 PDF 파일 경로
    """
    print_banner()
    
    print("🚀 AutoDesign 파이프라인 시작")
    print("=" * 60)
    
    # 출력 디렉토리 설정
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    
    # Step 1: 스타일 결정
    print("\n📌 Step 1/3: 스타일 결정")
    print("-" * 40)
    
    if style_type:
        # 타입으로부터 스타일 생성
        print(f"   🎨 선택된 타입: {style_type}")
        style = create_style_from_type(style_type)
        style_json_path = f"{output_dir}/style_analysis.json"
        with open(style_json_path, "w", encoding="utf-8") as f:
            json.dump(style, f, ensure_ascii=False, indent=2)
        print(f"   ✅ {style_type} 스타일 가이드 적용")
        
    elif reference_image and os.path.exists(reference_image):
        # 레퍼런스 이미지에서 스타일 분석
        print(f"   📁 레퍼런스 이미지: {reference_image}")
        style_result = analyze_reference_image(reference_image)
        style_json_path = f"{output_dir}/style_analysis.json"
        if style_result:
            save_style_json(style_result, style_json_path)
    else:
        print("   ⚠️ 스타일 지정 없음 - 기본 미니멀 스타일 사용")
        style = create_style_from_type("Minimal")
        style_json_path = f"{output_dir}/style_analysis.json"
        with open(style_json_path, "w", encoding="utf-8") as f:
            json.dump(style, f, ensure_ascii=False, indent=2)
    
    # Step 2: 레이아웃 생성
    print("\n📌 Step 2/3: AI 레이아웃 생성")
    print("-" * 40)
    
    if content is None:
        content = get_sample_content()
    
    # 스타일 로드
    with open(style_json_path, "r", encoding="utf-8") as f:
        style = json.load(f)
    
    html_code = generate_layout_html(content, style)
    
    if not html_code:
        print("❌ 레이아웃 생성 실패")
        return None
    
    html_path = save_layout_html(html_code, f"{output_dir}/design_layout.html")
    
    # Step 3: PDF 렌더링
    print("\n📌 Step 3/3: PDF 렌더링")
    print("-" * 40)
    
    pdf_path = f"{output_dir}/{output_name}.pdf"
    result = render_html_to_pdf(html_path, pdf_path)
    
    if result:
        print("\n" + "=" * 60)
        print("🎉 AutoDesign 파이프라인 완료!")
        print("=" * 60)
        print(f"\n📄 생성된 파일:")
        print(f"   • HTML: {html_path}")
        print(f"   • PDF:  {result}")
        print(f"\n💡 PDF 열기: open {result}")
        return result
    
    return None


def get_sample_content() -> dict:
    """샘플 콘텐츠 반환"""
    return {
        "title": "2026년 사업 제안서",
        "subtitle": "AI 기반 디자인 자동화 솔루션",
        "body": """
AutoDesign은 혁신적인 AI 기술을 활용하여 PDF 문서 디자인을 자동화합니다.

기존의 복잡한 디자인 작업 프로세스를 간소화하고, 
누구나 전문가 수준의 디자인 결과물을 얻을 수 있도록 지원합니다.

우리의 핵심 기술:
• 스타일 학습: 레퍼런스 이미지에서 디자인 스타일 자동 추출
• 레이아웃 생성: AI 기반 최적 배치 알고리즘
• PDF 렌더링: 고품질 인쇄용 출력 지원
        """,
        "highlights": [
            "🚀 제작 시간 90% 단축",
            "🎨 전문 디자이너 수준 품질",
            "💰 디자인 비용 절감"
        ],
        "footer": "AutoDesign | contact@autodesign.ai | 2026"
    }


def interactive_mode(style_type: str = None):
    """대화형 모드"""
    print_banner()
    
    print("\n🎯 대화형 모드로 실행합니다.\n")
    
    # 타입 선택 (지정되지 않은 경우)
    if not style_type:
        print("📊 사용 가능한 스타일 타입:")
        types = list_available_types()
        for i, t in enumerate(types):
            print(f"   {i+1}. {t}")
        
        type_input = input("\n🎨 타입 선택 (번호 또는 이름, Enter=Minimal): ").strip()
        
        if type_input.isdigit() and 0 < int(type_input) <= len(types):
            style_type = types[int(type_input) - 1]
        elif type_input:
            style_type = type_input
        else:
            style_type = "Minimal"
    
    print(f"\n✅ 선택된 스타일: {style_type}")
    
    # 콘텐츠 입력
    print("\n📝 콘텐츠 정보를 입력하세요:")
    title = input("   제목: ").strip() or "제목 없음"
    subtitle = input("   부제목 (선택): ").strip()
    body = input("   본문 (여러 줄은 \\n 사용): ").strip().replace("\\n", "\n")
    footer = input("   하단 정보 (선택): ").strip()
    
    content = {
        "title": title,
        "subtitle": subtitle,
        "body": body if body else "본문 내용을 입력해주세요.",
        "footer": footer
    }
    
    # 출력 파일명
    output_name = input("\n📄 출력 파일명 (기본: autodesign_output): ").strip() or "autodesign_output"
    
    # 파이프라인 실행
    run_pipeline(style_type=style_type, content=content, output_name=output_name)


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="AutoDesign PDF - AI 기반 PDF 디자인 자동 생성기"
    )
    parser.add_argument(
        "--type", "-t",
        help="스타일 타입 (Minimal, Swiss, Corporate, Modern 등)"
    )
    parser.add_argument(
        "--reference", "-r",
        help="레퍼런스 디자인 이미지 경로"
    )
    parser.add_argument(
        "--content", "-c",
        help="콘텐츠 JSON 파일 경로"
    )
    parser.add_argument(
        "--output", "-o",
        default="autodesign_output",
        help="출력 파일명 (확장자 제외)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="데모 모드 (샘플 콘텐츠로 실행)"
    )
    parser.add_argument(
        "--list-types",
        action="store_true",
        help="사용 가능한 스타일 타입 목록 보기"
    )
    
    args = parser.parse_args()
    
    if args.list_types:
        print_available_types()
    elif args.demo:
        run_pipeline(style_type=args.type, reference_image=args.reference, output_name=args.output)
    elif args.content:
        with open(args.content, "r", encoding="utf-8") as f:
            content = json.load(f)
        run_pipeline(style_type=args.type, reference_image=args.reference, content=content, output_name=args.output)
    else:
        interactive_mode(args.type)


if __name__ == "__main__":
    main()

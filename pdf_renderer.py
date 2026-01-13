"""
PDF 렌더러 (PDF Renderer)
AutoDesign PDF 프로젝트 - Step 5

HTML/CSS 디자인을 PDF 파일로 변환
Playwright (Chromium) 기반 고품질 렌더링
"""

import os
import asyncio
from playwright.async_api import async_playwright


async def render_html_to_pdf_async(html_path: str, output_path: str = None) -> str:
    """
    HTML 파일을 PDF로 변환 (비동기)
    
    Args:
        html_path: 입력 HTML 파일 경로
        output_path: 출력 PDF 파일 경로 (기본: HTML 파일명.pdf)
        
    Returns:
        str: 생성된 PDF 파일 경로
    """
    print("=" * 60)
    print("📄 PDF 렌더러 (PDF Renderer)")
    print("=" * 60)
    
    # 절대 경로로 변환
    html_path = os.path.abspath(html_path)
    
    # 파일 존재 확인
    if not os.path.exists(html_path):
        print(f"❌ HTML 파일을 찾을 수 없습니다: {html_path}")
        return None
    
    print(f"\n📁 입력 파일: {html_path}")
    
    # 출력 경로 설정
    if output_path is None:
        base_name = os.path.splitext(html_path)[0]
        output_path = f"{base_name}.pdf"
    
    output_path = os.path.abspath(output_path)
    
    # 출력 디렉토리 생성
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    
    print(f"📄 출력 파일: {output_path}")
    print("\n📌 PDF 렌더링 중...")
    
    try:
        async with async_playwright() as p:
            # Chromium 브라우저 실행
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # HTML 파일 로드
            await page.goto(f"file://{html_path}")
            
            # 페이지 로딩 대기
            await page.wait_for_load_state("networkidle")
            
            # PDF 생성 (A4 크기)
            await page.pdf(
                path=output_path,
                format="A4",
                print_background=True,
                margin={
                    "top": "0mm",
                    "right": "0mm", 
                    "bottom": "0mm",
                    "left": "0mm"
                }
            )
            
            await browser.close()
        
        # 파일 크기 확인
        file_size = os.path.getsize(output_path)
        file_size_kb = file_size / 1024
        
        print(f"\n   ✅ PDF 생성 완료!")
        print(f"   📦 파일 크기: {file_size_kb:.1f} KB")
        print(f"   📁 저장 위치: {output_path}")
        
        return output_path
        
    except Exception as e:
        print(f"\n   ❌ PDF 렌더링 실패: {e}")
        return None


def render_html_to_pdf(html_path: str, output_path: str = None) -> str:
    """
    HTML 파일을 PDF로 변환 (동기 래퍼)
    
    Args:
        html_path: 입력 HTML 파일 경로
        output_path: 출력 PDF 파일 경로
        
    Returns:
        str: 생성된 PDF 파일 경로
    """
    return asyncio.run(render_html_to_pdf_async(html_path, output_path))


async def render_html_string_to_pdf_async(html_string: str, output_path: str) -> str:
    """
    HTML 문자열을 PDF로 변환 (비동기)
    """
    print("📌 HTML 문자열에서 PDF 생성 중...")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # HTML 문자열 로드
            await page.set_content(html_string)
            await page.wait_for_load_state("networkidle")
            
            # PDF 생성
            await page.pdf(
                path=output_path,
                format="A4",
                print_background=True,
                margin={"top": "0mm", "right": "0mm", "bottom": "0mm", "left": "0mm"}
            )
            
            await browser.close()
        
        print(f"   ✅ PDF 저장됨: {output_path}")
        return output_path
        
    except Exception as e:
        print(f"   ❌ 변환 실패: {e}")
        return None


def render_html_string_to_pdf(html_string: str, output_path: str) -> str:
    """HTML 문자열을 PDF로 변환 (동기 래퍼)"""
    return asyncio.run(render_html_string_to_pdf_async(html_string, output_path))


# 테스트 실행
if __name__ == "__main__":
    # 레이아웃 생성기에서 만든 HTML을 PDF로 변환
    html_file = "output/design_layout.html"
    pdf_output = "output/design_output.pdf"
    
    if os.path.exists(html_file):
        result = render_html_to_pdf(html_file, pdf_output)
        
        if result:
            print("\n" + "=" * 60)
            print("✅ PDF 렌더링 완료!")
            print(f"   파일 열기: open {result}")
            print("=" * 60)
    else:
        print(f"❌ HTML 파일이 없습니다. 먼저 layout_generator.py를 실행하세요.")

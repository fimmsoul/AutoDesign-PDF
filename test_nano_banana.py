"""
Nano Banana Pro (Gemini 3 Pro Image) 연동 테스트
AutoDesign PDF 프로젝트 - Step 2
"""

import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

# .env 파일에서 API 키 로드
load_dotenv()

def test_nano_banana_pro():
    """Nano Banana Pro (Gemini 3 Pro Image) 테스트"""
    
    print("=" * 60)
    print("🍌 Nano Banana Pro (Gemini 3 Pro Image) API 테스트")
    print("=" * 60)
    
    # API 클라이언트 초기화
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    if not api_key:
        print("❌ API 키가 설정되지 않았습니다. .env 파일을 확인하세요.")
        return False
    
    print(f"\n📌 API 키 확인: {api_key[:10]}...{api_key[-4:]}")
    
    # Gemini 클라이언트 생성
    client = genai.Client(api_key=api_key)
    
    # 모델 설정
    model_name = "gemini-3-pro-image-preview"
    print(f"\n📌 사용 모델: {model_name}")
    
    # 이미지 생성 프롬프트
    prompt = "Generate an image: A modern minimal business card design with blue gradient background, professional typography, clean layout, high quality"
    print(f"\n📌 이미지 생성 테스트...")
    print(f"   프롬프트: '{prompt[:50]}...'")
    
    os.makedirs("output", exist_ok=True)
    
    try:
        # generate_content를 사용하여 이미지 생성
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            )
        )
        
        # 응답에서 이미지 추출
        image_found = False
        
        for part in response.candidates[0].content.parts:
            if hasattr(part, 'inline_data') and part.inline_data:
                if part.inline_data.mime_type.startswith("image/"):
                    # 이미지 저장
                    image_data = part.inline_data.data
                    output_path = "output/test_gemini3_pro_image.png"
                    
                    with open(output_path, "wb") as f:
                        f.write(image_data)
                    
                    print(f"\n   ✅ 이미지 생성 성공!")
                    print(f"   📁 저장 위치: {os.path.abspath(output_path)}")
                    image_found = True
                    break
            
            if hasattr(part, 'text') and part.text:
                print(f"\n   📝 텍스트 응답: {part.text[:200]}...")
        
        if not image_found:
            print("\n   ⚠️ 이미지가 응답에 포함되지 않았습니다.")
            return False
            
        return True
            
    except Exception as e:
        error_msg = str(e)
        print(f"\n   ❌ 오류 발생: {error_msg}")
        
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            print("\n   💡 Rate limit 초과 - 잠시 후 다시 시도하세요.")
        elif "billing" in error_msg.lower():
            print("\n   💡 결제 등록이 필요할 수 있습니다.")
        
        return False

def main():
    """메인 실행"""
    success = test_nano_banana_pro()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Nano Banana Pro 연동 테스트 완료!")
        print("   이제 AI 이미지 생성 기능을 사용할 수 있습니다.")
    else:
        print("⚠️ 테스트 실패.")
    print("=" * 60)

if __name__ == "__main__":
    main()

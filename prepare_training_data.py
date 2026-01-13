"""
LoRA 학습 데이터 준비
AutoDesign PDF 프로젝트

레퍼런스 이미지들에 대한 캡션 자동 생성
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

REFERENCE_FOLDER = "/Users/davidkym/Desktop/Designer/Reference Data"
OUTPUT_DIR = "/Users/davidkym/Desktop/Designer/training_data"


def get_image_files(folder_path: str) -> list:
    """이미지 파일 목록 가져오기"""
    extensions = {'.jpg', '.jpeg', '.png', '.webp'}
    folder = Path(folder_path)
    return [str(f) for f in folder.iterdir() if f.suffix.lower() in extensions]


def generate_caption(client: genai.Client, image_path: str) -> str:
    """이미지에 대한 학습용 캡션 생성"""
    
    with open(image_path, "rb") as f:
        image_data = f.read()
    
    ext = Path(image_path).suffix.lower()
    mime_types = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}
    mime_type = mime_types.get(ext, 'image/jpeg')
    
    prompt = """이 디자인 이미지를 설명하는 짧은 캡션을 작성해주세요.

형식: "a [스타일] design with [주요 특징], [색상], [레이아웃], [용도]"

예시:
- "a minimal design with clean typography, black and white colors, grid layout, for business proposal"
- "a swiss style poster with bold helvetica font, red and white colors, asymmetric layout"

캡션만 반환하세요 (한 줄, 영어로)."""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=[
                types.Part.from_bytes(data=image_data, mime_type=mime_type),
                prompt
            ]
        )
        return response.text.strip().strip('"').strip("'")
    except Exception as e:
        return f"a minimal design document with clean layout"


def prepare_training_data():
    """학습 데이터 준비 (이미지 + 캡션)"""
    
    print("=" * 60)
    print("📦 LoRA 학습 데이터 준비")
    print("=" * 60)
    
    # 이미지 목록
    image_files = get_image_files(REFERENCE_FOLDER)
    total = len(image_files)
    
    print(f"\n📁 레퍼런스 폴더: {REFERENCE_FOLDER}")
    print(f"📊 이미지 수: {total}장")
    
    if total == 0:
        print("❌ 이미지를 찾을 수 없습니다.")
        return
    
    # 출력 폴더 생성
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # API 클라이언트
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    # 캡션 생성
    print("\n📌 AI가 각 이미지에 대한 캡션을 생성하고 있습니다...")
    
    captions = []
    
    for i, image_path in enumerate(image_files):
        filename = Path(image_path).name
        print(f"   [{i+1}/{total}] {filename[:40]}...")
        
        caption = generate_caption(client, image_path)
        
        # 파일 복사 및 캡션 저장
        new_name = f"image_{i:03d}{Path(image_path).suffix}"
        new_path = os.path.join(OUTPUT_DIR, new_name)
        
        # 이미지 복사
        import shutil
        shutil.copy(image_path, new_path)
        
        # 캡션 저장 (같은 이름의 .txt 파일)
        caption_path = os.path.join(OUTPUT_DIR, f"image_{i:03d}.txt")
        with open(caption_path, "w", encoding="utf-8") as f:
            f.write(caption)
        
        captions.append({
            "image": new_name,
            "caption": caption
        })
    
    # 메타데이터 저장
    metadata_path = os.path.join(OUTPUT_DIR, "metadata.json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(captions, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 학습 데이터 준비 완료!")
    print(f"   📁 저장 위치: {OUTPUT_DIR}")
    print(f"   📊 총 {len(captions)}개 이미지+캡션 쌍")
    
    # 샘플 캡션 출력
    print("\n📝 샘플 캡션:")
    for item in captions[:3]:
        print(f"   • {item['image']}: {item['caption'][:60]}...")
    
    return OUTPUT_DIR


if __name__ == "__main__":
    prepare_training_data()

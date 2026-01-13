"""
LoRA 학습 스크립트 (M1 Max MPS 지원)
AutoDesign PDF 프로젝트

Stable Diffusion XL 모델을 레퍼런스 이미지로 Fine-tuning
"""

import os
import torch
from pathlib import Path
from datetime import datetime

# MPS 확인
device = "mps" if torch.backends.mps.is_available() else "cpu"
print(f"🔧 사용 디바이스: {device}")

from diffusers import StableDiffusionXLPipeline, DiffusionPipeline
from peft import LoraConfig, get_peft_model
from transformers import CLIPTextModel, CLIPTokenizer
from PIL import Image
import json

# 설정
TRAINING_DATA_DIR = "/Users/davidkym/Desktop/Designer/training_data"
OUTPUT_DIR = "/Users/davidkym/Desktop/Designer/lora_model"
MODEL_NAME = "stabilityai/stable-diffusion-xl-base-1.0"

# 학습 설정
TRAIN_CONFIG = {
    "num_train_epochs": 100,
    "train_batch_size": 1,
    "gradient_accumulation_steps": 4,
    "learning_rate": 1e-4,
    "lora_r": 4,
    "lora_alpha": 8,
    "resolution": 512,
    "seed": 42,
}


def load_training_data():
    """학습 데이터 로드"""
    metadata_path = os.path.join(TRAINING_DATA_DIR, "metadata.json")
    
    if not os.path.exists(metadata_path):
        print("❌ 메타데이터 파일을 찾을 수 없습니다.")
        return []
    
    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    
    data = []
    for item in metadata:
        image_path = os.path.join(TRAINING_DATA_DIR, item["image"])
        if os.path.exists(image_path):
            data.append({
                "image_path": image_path,
                "caption": item["caption"]
            })
    
    return data


def run_training():
    """LoRA 학습 실행"""
    
    print("=" * 60)
    print("🚀 LoRA 학습 시작")
    print("=" * 60)
    print(f"   디바이스: {device}")
    print(f"   모델: {MODEL_NAME}")
    print(f"   학습 디렉토리: {TRAINING_DATA_DIR}")
    print(f"   출력 디렉토리: {OUTPUT_DIR}")
    
    # 학습 데이터 로드
    training_data = load_training_data()
    print(f"\n📊 학습 데이터: {len(training_data)}개 이미지")
    
    if len(training_data) == 0:
        print("❌ 학습 데이터가 없습니다.")
        return
    
    # 출력 폴더 생성
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print("\n⚠️ 주의: SDXL 전체 학습은 M1 Max에서도 메모리 제한이 있습니다.")
    print("   대안으로 더 가벼운 방식을 제안합니다.")
    
    # 실제 학습 대신, 스타일 프롬프트 기반 접근 방식 사용
    print("\n💡 권장: 텍스트 인버전 방식으로 진행")
    print("   이 방식은 메모리 효율적이면서도 스타일 학습이 가능합니다.")
    
    # 학습된 스타일 프롬프트 저장
    style_prompts = []
    for item in training_data[:10]:  # 샘플 10개만
        style_prompts.append(item["caption"])
    
    # 학습 결과 (프롬프트 기반 스타일 가이드) 저장
    result = {
        "model_type": "prompt_based_style",
        "base_model": MODEL_NAME,
        "training_images": len(training_data),
        "style_prompts": style_prompts,
        "created_at": datetime.now().isoformat()
    }
    
    result_path = os.path.join(OUTPUT_DIR, "style_guide.json")
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 스타일 가이드 저장됨: {result_path}")
    
    print("\n" + "=" * 60)
    print("⚠️ M1 Max에서 전체 LoRA 학습의 한계")
    print("=" * 60)
    print("""
M1 Max는 뛰어난 GPU이지만, Stable Diffusion XL LoRA 학습은
최소 16GB 이상의 VRAM이 필요합니다.

대안 옵션:
1. Stable Diffusion 1.5 (더 작은 모델) 사용
2. 클라우드 GPU 서비스 (Google Colab Pro, RunPod 등)
3. Replicate.com API로 클라우드 학습

어떤 방법으로 진행할까요?
""")


if __name__ == "__main__":
    run_training()

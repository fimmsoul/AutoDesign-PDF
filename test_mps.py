"""
M1 Max MPS (Metal Performance Shaders) 가속 테스트 스크립트
AutoDesign PDF 프로젝트 - 환경 검증용
"""

import torch
import platform

def check_mps_availability():
    """MPS 가속 가능 여부 확인"""
    print("=" * 60)
    print("🍎 Apple Silicon MPS 가속 환경 테스트")
    print("=" * 60)
    
    # 시스템 정보
    print(f"\n📌 시스템 정보:")
    print(f"   • Platform: {platform.platform()}")
    print(f"   • Processor: {platform.processor()}")
    print(f"   • Python: {platform.python_version()}")
    print(f"   • PyTorch: {torch.__version__}")
    
    # MPS 지원 확인
    print(f"\n📌 MPS 지원 상태:")
    mps_built = torch.backends.mps.is_built()
    mps_available = torch.backends.mps.is_available()
    
    print(f"   • MPS 빌드 여부: {'✅ 지원됨' if mps_built else '❌ 미지원'}")
    print(f"   • MPS 사용 가능: {'✅ 사용 가능' if mps_available else '❌ 사용 불가'}")
    
    return mps_available

def run_mps_benchmark():
    """MPS 가속 성능 벤치마크"""
    import time
    
    if not torch.backends.mps.is_available():
        print("\n❌ MPS를 사용할 수 없습니다.")
        return
    
    device = torch.device("mps")
    print(f"\n📌 MPS 벤치마크 테스트:")
    print(f"   • 사용 디바이스: {device}")
    
    # 행렬 연산 테스트 (AI 연산의 핵심)
    matrix_size = 4096
    print(f"\n   [테스트] {matrix_size}x{matrix_size} 행렬 곱셈 연산...")
    
    # CPU 테스트
    a_cpu = torch.randn(matrix_size, matrix_size)
    b_cpu = torch.randn(matrix_size, matrix_size)
    
    start = time.time()
    c_cpu = torch.mm(a_cpu, b_cpu)
    cpu_time = time.time() - start
    print(f"   • CPU 연산 시간: {cpu_time:.4f}초")
    
    # MPS (GPU) 테스트
    a_mps = a_cpu.to(device)
    b_mps = b_cpu.to(device)
    
    # 워밍업
    _ = torch.mm(a_mps, b_mps)
    torch.mps.synchronize()
    
    start = time.time()
    c_mps = torch.mm(a_mps, b_mps)
    torch.mps.synchronize()  # GPU 연산 완료 대기
    mps_time = time.time() - start
    print(f"   • MPS 연산 시간: {mps_time:.4f}초")
    
    # 속도 비교
    speedup = cpu_time / mps_time
    print(f"\n   🚀 MPS 가속 효과: {speedup:.2f}배 빠름!")
    
    # 결과 검증
    c_mps_cpu = c_mps.to("cpu")
    is_close = torch.allclose(c_cpu, c_mps_cpu, rtol=1e-3, atol=1e-3)
    print(f"   • 연산 정확도 검증: {'✅ 통과' if is_close else '⚠️ 오차 발생'}")
    
    return speedup

def main():
    """메인 실행 함수"""
    mps_available = check_mps_availability()
    
    if mps_available:
        print("\n" + "=" * 60)
        speedup = run_mps_benchmark()
        print("\n" + "=" * 60)
        print("✅ M1 Max MPS 가속 환경이 정상적으로 설정되었습니다!")
        print("   이제 AI 모델을 MPS 디바이스에서 실행할 수 있습니다.")
        print("=" * 60)
    else:
        print("\n❌ MPS 가속을 사용할 수 없습니다.")
        print("   Apple Silicon Mac인지 확인해주세요.")

if __name__ == "__main__":
    main()

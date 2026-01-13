"""
AutoDesign PDF - 웹 서버
Flask 기반 웹 UI
"""

import os
import json
import uuid
from flask import Flask, render_template, request, jsonify, send_file
from dotenv import load_dotenv

# 모듈 임포트
from style_database import get_unified_types, get_style_guide_for_type
from layout_generator import generate_layout_html, save_layout_html
from pdf_renderer import render_html_to_pdf

load_dotenv()

app = Flask(__name__, template_folder='templates', static_folder='static')

# 타입별 색상 팔레트
COLOR_PALETTES = {
    "Swiss": [
        {"hex": "#000000"}, {"hex": "#ffffff"}, {"hex": "#ff0000"},
        {"hex": "#333333"}, {"hex": "#e0e0e0"}
    ],
    "Minimal": [
        {"hex": "#1a1a1a"}, {"hex": "#f5f5f5"}, {"hex": "#888888"},
        {"hex": "#ffffff"}, {"hex": "#cccccc"}
    ],
    "Corporate": [
        {"hex": "#1a365d"}, {"hex": "#2b6cb0"}, {"hex": "#e2e8f0"},
        {"hex": "#1a202c"}, {"hex": "#ffffff"}
    ],
    "Modern": [
        {"hex": "#2d3748"}, {"hex": "#4a5568"}, {"hex": "#edf2f7"},
        {"hex": "#1a202c"}, {"hex": "#a0aec0"}
    ],
    "Classic": [
        {"hex": "#2c3e50"}, {"hex": "#8b4513"}, {"hex": "#f5f5dc"},
        {"hex": "#333333"}, {"hex": "#fffff0"}
    ]
}


@app.route('/')
def index():
    """메인 페이지"""
    return render_template('index.html')


@app.route('/api/types')
def get_types():
    """사용 가능한 스타일 타입 목록"""
    types = get_unified_types()
    if not types:
        # 기본 타입 제공
        types = {
            "Minimal": {"name": "Minimal", "count": 20, "color_tone": "모노톤", "use_case": "제안서"},
            "Swiss": {"name": "Swiss", "count": 17, "color_tone": "모노톤", "use_case": "포스터"},
            "Corporate": {"name": "Corporate", "count": 5, "color_tone": "블루", "use_case": "제안서"},
            "Modern": {"name": "Modern", "count": 4, "color_tone": "뉴트럴", "use_case": "브로셔"}
        }
    return jsonify(types)


@app.route('/api/generate', methods=['POST'])
def generate_design():
    """디자인 생성 API"""
    try:
        data = request.json
        
        style_type = data.get('type', 'Minimal')
        content = {
            "title": data.get('title', '제목'),
            "subtitle": data.get('subtitle', ''),
            "body": data.get('body', ''),
            "highlights": data.get('highlights', []),
            "footer": data.get('footer', '')
        }
        
        # 고유 ID 생성
        job_id = str(uuid.uuid4())[:8]
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        
        # 스타일 가이드 생성
        type_info = get_style_guide_for_type(style_type) or {"name": style_type}
        
        style = {
            "color_palette": COLOR_PALETTES.get(style_type, COLOR_PALETTES["Minimal"]),
            "style_analysis": {
                "design_style": style_type,
                "mood": "전문적",
                "layout": {"structure": "Grid", "alignment": "중앙정렬"},
                "keywords": type_info.get("keywords", [])
            }
        }
        
        # HTML 생성 (실제 레퍼런스 이미지 기반)
        html_code = generate_layout_html(content, style, type_name=style_type)
        if not html_code:
            return jsonify({"error": "레이아웃 생성 실패"}), 500
        
        html_path = f"{output_dir}/design_{job_id}.html"
        save_layout_html(html_code, html_path)
        
        # PDF 생성
        pdf_path = f"{output_dir}/design_{job_id}.pdf"
        result = render_html_to_pdf(html_path, pdf_path)
        
        if not result:
            return jsonify({"error": "PDF 렌더링 실패"}), 500
        
        return jsonify({
            "success": True,
            "job_id": job_id,
            "pdf_path": pdf_path,
            "html_path": html_path
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/download/<job_id>')
def download_pdf(job_id):
    """PDF 다운로드"""
    pdf_path = f"output/design_{job_id}.pdf"
    if os.path.exists(pdf_path):
        return send_file(pdf_path, as_attachment=True, download_name=f"autodesign_{job_id}.pdf")
    return jsonify({"error": "파일을 찾을 수 없습니다"}), 404


@app.route('/api/preview/<job_id>')
def preview_html(job_id):
    """HTML 미리보기"""
    html_path = f"output/design_{job_id}.html"
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "파일을 찾을 수 없습니다", 404


if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🚀 AutoDesign PDF 웹 서버 시작")
    print("=" * 50)
    print("\n📌 브라우저에서 접속: http://localhost:8080")
    print("   종료하려면 Ctrl+C\n")
    app.run(debug=True, host='0.0.0.0', port=8080)

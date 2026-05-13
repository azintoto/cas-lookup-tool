# 🔬 CAS Number Lookup Tool

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://name-to-casnumber.streamlit.app/)

화합물 이름을 입력하면 **PubChem** 및 **NCI CIR** 데이터베이스를 통해 CAS 번호를 자동으로 검색해주는 Streamlit 웹앱입니다.

## 기능

- 여러 화합물 이름을 한 번에 검색 (줄바꿈 구분)
- TXT / CSV / Excel 파일 업로드 지원
- CAS 번호가 없는 화합물은 `❌ 없음`으로 표시
- PubChem CID 링크 제공
- 결과 CSV 다운로드

## 검색 순서

1. **PubChem** REST API  
2. **NCI Chemical Identifier Resolver (CIR)**

## 로컬 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Cloud 배포

🌐 **[https://name-to-casnumber.streamlit.app/](https://name-to-casnumber.streamlit.app/)**

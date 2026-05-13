"""
CAS Number Lookup Tool
======================
화합물 이름으로 CAS 번호를 검색합니다.
PubChem REST API를 우선 사용하고, 없을 경우 NCI CIR로 보완합니다.
"""

import re
import time
import requests
import pandas as pd
import streamlit as st

# ──────────────────────────────────────────────
# 상수
# ──────────────────────────────────────────────
CAS_RE = re.compile(r"^\d{2,7}-\d{2}-\d$")
PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
CIR_BASE = "https://cactus.nci.nih.gov/chemical/structure"   # NCI CIR
TIMEOUT = 10


# ──────────────────────────────────────────────
# 검색 함수
# ──────────────────────────────────────────────

def _is_cas(s: str) -> bool:
    return bool(CAS_RE.match(s.strip()))


def search_pubchem(name: str) -> str | None:
    """PubChem Synonyms API로 CAS 번호 검색."""
    try:
        url = f"{PUBCHEM_BASE}/compound/name/{requests.utils.quote(name)}/synonyms/JSON"
        r = requests.get(url, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        synonyms = r.json()["InformationList"]["Information"][0]["Synonym"]
        for syn in synonyms:
            if _is_cas(syn):
                return syn.strip()
    except Exception:
        pass
    return None


def search_cir(name: str) -> str | None:
    """NCI Chemical Identifier Resolver로 CAS 번호 검색."""
    try:
        url = f"{CIR_BASE}/{requests.utils.quote(name)}/cas/plain"
        r = requests.get(url, timeout=TIMEOUT)
        if r.status_code == 200:
            lines = [l.strip() for l in r.text.strip().splitlines() if l.strip()]
            for line in lines:
                if _is_cas(line):
                    return line
    except Exception:
        pass
    return None


def lookup_cas(name: str) -> dict:
    """화합물 이름 → CAS 번호 검색 (PubChem → CIR 순서)."""
    result = {
        "화합물명": name,
        "CAS No.": None,
        "출처": None,
        "PubChem CID": None,
    }

    # 1) PubChem
    cas = search_pubchem(name)
    if cas:
        result["CAS No."] = cas
        result["출처"] = "PubChem"
        # CID 추가 조회
        try:
            cid_url = f"{PUBCHEM_BASE}/compound/name/{requests.utils.quote(name)}/cids/JSON"
            cr = requests.get(cid_url, timeout=TIMEOUT)
            if cr.status_code == 200:
                cids = cr.json()["IdentifierList"]["CID"]
                result["PubChem CID"] = cids[0]
        except Exception:
            pass
        return result

    # 2) CIR (NCI)
    cas = search_cir(name)
    if cas:
        result["CAS No."] = cas
        result["출처"] = "NCI CIR"
        return result

    return result


# ──────────────────────────────────────────────
# Streamlit UI
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="CAS No. Lookup",
    page_icon="🔬",
    layout="wide",
)

st.title("🔬 CAS Number Lookup")
st.caption("화합물 이름으로 CAS 번호를 자동 검색합니다. (PubChem → NCI CIR 순서로 조회)")

# ── 입력 패널 ──────────────────────────────────
with st.expander("📋 화합물 이름 입력", expanded=True):
    st.markdown(
        "한 줄에 화합물 이름을 **하나씩** 입력하세요.  \n"
        "또는 아래 **파일 업로드** 탭에서 텍스트/엑셀 파일을 올릴 수 있습니다."
    )

    tab_text, tab_file = st.tabs(["✏️ 직접 입력", "📁 파일 업로드"])

    compound_names: list[str] = []

    with tab_text:
        raw = st.text_area(
            "화합물 이름 목록",
            placeholder="aspirin\ncaffeine\nibuprofen\n...",
            height=200,
            label_visibility="collapsed",
        )
        if raw.strip():
            compound_names = [
                ln.strip() for ln in raw.splitlines() if ln.strip()
            ]

    with tab_file:
        uploaded = st.file_uploader(
            "TXT 또는 Excel 파일 업로드",
            type=["txt", "xlsx", "xls", "csv"],
        )
        if uploaded is not None:
            fname = uploaded.name.lower()
            if fname.endswith(".txt"):
                content = uploaded.read().decode("utf-8", errors="replace")
                compound_names = [
                    ln.strip() for ln in content.splitlines() if ln.strip()
                ]
            elif fname.endswith(".csv"):
                df_up = pd.read_csv(uploaded, header=None)
                compound_names = df_up.iloc[:, 0].dropna().astype(str).str.strip().tolist()
                compound_names = [c for c in compound_names if c]
            else:
                df_up = pd.read_excel(uploaded, header=None)
                compound_names = df_up.iloc[:, 0].dropna().astype(str).str.strip().tolist()
                compound_names = [c for c in compound_names if c]

            if compound_names:
                st.success(f"{len(compound_names)}개 화합물 이름 불러왔습니다.")

# 검색할 목록 미리보기
if compound_names:
    with st.expander(f"검색 대상 목록 ({len(compound_names)}개)", expanded=False):
        st.write(compound_names)

# ── 검색 버튼 ──────────────────────────────────
search_btn = st.button(
    "🔍 CAS No. 검색",
    disabled=not compound_names,
    type="primary",
    use_container_width=True,
)

if search_btn and compound_names:
    results = []
    progress = st.progress(0, text="검색 중...")
    status_box = st.empty()

    total = len(compound_names)
    for i, name in enumerate(compound_names):
        status_box.info(f"검색 중: **{name}** ({i + 1}/{total})")
        res = lookup_cas(name)
        results.append(res)
        progress.progress((i + 1) / total, text=f"진행 중... {i+1}/{total}")
        time.sleep(0.25)   # PubChem rate-limit 회피

    progress.empty()
    status_box.empty()

    # ── 결과 테이블 ────────────────────────────
    df = pd.DataFrame(results)
    df["CAS No."] = df["CAS No."].fillna("❌ 없음")
    df["출처"] = df["출처"].fillna("-")
    df["PubChem CID"] = df["PubChem CID"].apply(
        lambda x: f"[{int(x)}](https://pubchem.ncbi.nlm.nih.gov/compound/{int(x)})"
        if pd.notna(x) else "-"
    )

    found = (df["CAS No."] != "❌ 없음").sum()
    not_found = total - found

    col1, col2, col3 = st.columns(3)
    col1.metric("총 화합물", total)
    col2.metric("CAS 번호 찾음", found, delta=None)
    col3.metric("CAS 번호 없음", not_found, delta=None)

    st.markdown("### 검색 결과")
    st.dataframe(
        df,
        use_container_width=True,
        column_config={
            "화합물명": st.column_config.TextColumn("화합물명", width="medium"),
            "CAS No.": st.column_config.TextColumn("CAS No.", width="medium"),
            "출처": st.column_config.TextColumn("출처", width="small"),
            "PubChem CID": st.column_config.LinkColumn("PubChem CID", width="small"),
        },
        hide_index=True,
    )

    # ── 결과 다운로드 ──────────────────────────
    df_export = df.copy()
    df_export["PubChem CID"] = df_export["PubChem CID"].str.extract(r"\[(\d+)\]").fillna("-")

    csv_bytes = df_export.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇️ 결과 CSV 다운로드",
        data=csv_bytes,
        file_name="cas_lookup_results.csv",
        mime="text/csv",
        use_container_width=True,
    )

    # ── 없는 물질만 별도 표시 ──────────────────
    missing = df[df["CAS No."] == "❌ 없음"]["화합물명"].tolist()
    if missing:
        with st.expander(f"⚠️ CAS 번호를 찾지 못한 화합물 ({len(missing)}개)"):
            for m in missing:
                st.write(f"- {m}")

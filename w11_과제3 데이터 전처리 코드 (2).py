import pandas as pd

# 1. 원자료 읽기 (인코딩 지정)
ppi_raw = pd.read_csv("생산자물가지수(기본분류)_15143100.csv", encoding="utf-8-sig")
wage_raw = pd.read_csv("고용노동부 최저임금위원회_최저임금 결정현황 정보_20260608 (1).csv", encoding="cp949")

# 2. 문자열 공백·잠정치(' p)') 표기 정리 및 연간 요약열·불필요 행정열 분리
ppi_clean = ppi_raw.copy()
ppi_clean["계정코드"] = ppi_clean["계정코드"].str.strip()

month_cols = [c for c in ppi_clean.columns if "/" in c]
ppi_monthly_wide = ppi_clean[["계정코드"] + month_cols].copy()
ppi_monthly_wide.columns = ["계정코드"] + [c.replace(" p)", "").strip() for c in month_cols]

wage_clean = wage_raw[["적용연도", "시간급", "인상액", "인상률"]].rename(columns={
    "적용연도": "year",
    "시간급": "min_wage",
    "인상액": "wage_diff",
    "인상률": "wage_growth_pct"
}).sort_values("year").reset_index(drop=True)

# 3. 생산자물가지수 행·열 전치(.T) 및 시점 변수(year, month) 생성
ppi_long = ppi_monthly_wide.set_index("계정코드").T.reset_index()
ppi_long.columns.name = None
ppi_long = ppi_long.rename(columns={
    "index": "ym",
    "컴퓨터,전자및광학기기": "ppi_it_total",
    "반도체": "ppi_semicon",
    "컴퓨터및주변기기": "ppi_pc"
})
for col in ["ppi_it_total", "ppi_semicon", "ppi_pc"]:
    ppi_long[col] = ppi_long[col].astype(float)

ppi_long["year"] = ppi_long["ym"].str.slice(0, 4).astype(int)
ppi_long["month"] = ppi_long["ym"].str.slice(5, 7).astype(int)

# 4. 결측치 및 중복 행 점검 (모두 0건 확인)
print("결측치 합계:", ppi_long.isna().sum().sum(), wage_clean.isna().sum().sum())
print("중복 행 합계:", ppi_long.duplicated().sum(), wage_clean.duplicated().sum())

# 5. 최저임금 표와 연도(year) 기준 결합 (many_to_one 검증)
df = pd.merge(ppi_long, wage_clean, on="year", how="inner", validate="many_to_one")

# 6. 분석 기간(2021~2026) 필터 및 경계값 확인
df = df[(df["year"] >= 2021) & (df["year"] <= 2026)].copy()

# 7. 기준연도(2021년 연평균 = 100) 재지수화 및 상대 구매력 파생변수 생성
base_2021 = df[df["year"] == 2021].mean(numeric_only=True)
df["idx_it_total_2021"] = (df["ppi_it_total"] / base_2021["ppi_it_total"] * 100).round(2)
df["idx_semicon_2021"] = (df["ppi_semicon"] / base_2021["ppi_semicon"] * 100).round(2)
df["idx_pc_2021"] = (df["ppi_pc"] / base_2021["ppi_pc"] * 100).round(2)
df["idx_wage_2021"] = (df["min_wage"] / base_2021["min_wage"] * 100).round(2)
df["rel_power_semicon"] = (df["idx_wage_2021"] / df["idx_semicon_2021"] * 100).round(2)

# 8. 분석용 표 저장 및 최종 shape·head() 출력
cols_order = [
    "ym", "year", "month",
    "ppi_it_total", "ppi_semicon", "ppi_pc",
    "min_wage", "wage_diff", "wage_growth_pct",
    "idx_it_total_2021", "idx_semicon_2021", "idx_pc_2021", "idx_wage_2021", "rel_power_semicon"
]
df = df[cols_order]
df.to_csv("analysis_table.csv", index=False, encoding="utf-8-sig")

print("최종 분석용 표 shape:", df.shape)
print(df.head())
"""보고서 숫자를 노트북 셀, 원자료 항목(코드와 행), 계산 방식에 연결한다.
저장소 루트에서 실행: python evidence/build_number_trace.py
"""
import re
from pathlib import Path
import pandas as pd

BASE = "기준금리_월별_2015_2025.csv"
DEP = "저축성수신금리_신규취급액_2015_2025.csv"
LOAN = "대출금리_신규취급액_5항목_2015_2025.csv"
src = {
    "기준금리": f"{BASE}: 101000, CSV 2행",
    "저축성수신금리": f"{DEP}: BEABAA2, CSV 2행",
    "대출평균": f"{LOAN}: BECBLA01, CSV 2행",
    "기업대출": f"{LOAN}: BECBLA02, CSV 3행",
    "가계대출": f"{LOAN}: BECBLA03, CSV 4행",
    "주택담보대출": f"{LOAN}: BECBLA0302, CSV 5행",
    "일반신용대출": f"{LOAN}: BECBLA03051, CSV 6행",
}
def raw_names(*names):
    seq = []
    for name in names:
        if name.endswith("_금리차"):
            expanded = [name.removesuffix("_금리차"), "저축성수신금리"]
        else:
            expanded = [name]
        for val in expanded:
            if val not in seq:
                seq.append(val)
    return " / ".join(src[v] for v in seq)

# 기존 7절 계산 결과를 값 변경 없이 읽고 원자료 위치만 부가한다.
d = pd.read_csv("results/number_check.csv")
meta = []
for _, r in d.iterrows():
    item = r["보고서 수치"]
    section, symbol = r["노트북 절과 변수"].split(" ", 1)
    sec = int(section.removesuffix("절"))
    cell = f"rate-{2*sec:02d}"
    pos = ""
    period = ""
    equation = ""
    raw = ""
    output = ""
    if item == "전체 월수":
        pos = "1쪽 2. 자료 및 분석 방법"
        period = "2015/01~2025/12"
        raw = " / ".join(src.values())
        equation = "연월 기준 일대일 결합 후 len(df)"
        output = "analysis_table.csv"
    elif item == "변화폭 분석 월수":
        pos = "2쪽 표 1 주석"
        period = "2015/02~2025/12"
        raw = raw_names("기준금리")
        equation = "df.diff().iloc[1:] 후 len(delta)"
        output = "monthly_change.csv"
    elif item == "시차 공통표본 월수":
        pos = "3쪽 그림 3 주석"
        period = "목표월 2015/08~2025/12"
        raw = " / ".join(src.values())
        equation = "0~6개월 시차에서 공통으로 남는 delta.iloc[6:] 길이"
        output = "lag_corr.csv; number_check.csv"
    elif item in ["인상월 수","인하월 수","동결월 수"]:
        pos = "2쪽 표 1 머리글; 1쪽 헤드라인"
        period = "2015/02~2025/12"
        raw = raw_names("기준금리")
        group = item.split()[0]
        equation = f"기준금리 전월차 부호로 분류한 n.loc['{group}']"
        output = "monthly_change.csv; number_check.csv"
    elif item in ["인상월 금리차 확대 월 수","인상월 금리차 축소 월 수"]:
        pos = "1쪽 헤드라인; 4쪽 보완 점검"
        period = "2015/02~2025/12 인상월"
        raw = raw_names("기준금리","대출평균_금리차")
        equation = "대출평균 금리차 전월차의 부호별 개수(>1e-9 또는 <-1e-9)"
        output = "monthly_change.csv; number_check.csv"
    elif item in ["인상월 금리차 변화 중앙값","인상 방향 구간 금리차 변화","인하 방향 구간 금리차 변화",
                  "2015~19 인상월 평균","2015~19 인하월 평균","2020~25 인상월 평균","2020~25 인하월 평균",
                  "2023년 1월 제외 인상월 평균","인상 방향 구간 월 수","인하 방향 구간 월 수",
                  "첫 변경 전 미분류 월 수","2015~19 인상월 수"]:
        pos = "4쪽 표 2 및 보완 점검"
        period = "2015/02~2025/12"
        raw = raw_names("기준금리","대출평균_금리차")
        output = "robustness.csv; number_check.csv"
        if "중앙값" in item:
            equation="인상월 delta['대출평균_금리차'] 중앙값"
        elif "구간 금리차 변화" in item:
            equation="동결월은 직전 변경 방향 ffill → 방향별 금리차 변화 평균"
        elif "2015~19" in item:
            period="2015/02~2019/12"
            equation="early_mean (기간과 인상·인하 방향으로 분할)" if "평균" in item else "early_n.loc['인상월']"
        elif "2020~25" in item:
            period="2020/01~2025/12"
            equation="late_mean (기간과 인상·인하 방향으로 분할)"
        elif "제외" in item:
            period="2015/02~2025/12 (2023/01 제외 민감도)"
            equation="지정 월 제외 후 인상월 금리차 변화 평균"
        elif "미분류" in item:
            equation="직전 금리 변경 방향을 아직 알 수 없는 월의 수"
        else:
            equation="직전 변경 방향별 월수(regime_n)"
    elif item == "금리차 수준 인상월-인하월":
        pos="2쪽 기존 과제 비교"
        period="2015/02~2025/12"
        raw=raw_names("기준금리","대출평균_금리차")
        equation="두 방향별 금리차 수준 평균의 차이(level_mean)"
        output="number_check.csv"
    elif (m := re.fullmatch(r"(인상월|인하월|동결월) (.+) 변화", item)):
        group,name = m.groups()
        raw=raw_names("기준금리",name)
        period="2015/02~2025/12"
        equation=f"mean_change.loc['{group}', '{name}']; 전월차를 분류 후 평균"
        output="event_change.csv; number_check.csv"
        if name in ("기준금리","저축성수신금리","대출평균","대출평균_금리차"):
            pos="1~2쪽 헤드라인·요약·표 1"
        elif name.endswith("_금리차"):
            pos="3쪽 그림 2"
        else:
            pos="분석 보조 수치"
    elif (m:=re.fullmatch(r"(\d)개월 (.+) 상관계수",item)):
        lag,name=m.groups()
        pos="3쪽 그림 3 및 보조 상품별 시차 분석"
        raw=raw_names("기준금리",name)
        period="목표월 2015/08~2025/12"
        equation=f"lag.loc[{lag},'{name}']; corr(기준금리 전월차 shift({lag}), 대상금리 전월차) 공통 125개월"
        output="lag_corr.csv; number_check.csv"
    elif (m:=re.fullmatch(r"(\d{4}/\d{2}) (.+)",item)):
        period,name=m.groups()
        pos="2쪽 금리 추이 또는 4~5쪽 검산"
        raw=raw_names(name)
        equation=f"원자료 '{period}' 열의 금리 수준(연 %)"
        output="analysis_table.csv; number_check.csv"
    elif (m:=re.fullmatch(r"2023년 1월 (.+) 변화",item)):
        name=m.group(1)
        pos="4쪽 2023년 1월 민감도; 5쪽 표 B 검산"
        raw=raw_names(name)
        period="2022/12 및 2023/01 원자료 열"
        equation=f"2023/01 {name} - 2022/12 {name}"
        output="monthly_change.csv; number_check.csv"
    elif (m:=re.fullmatch(r"(인상월|인하월) (대출 변화합|수신 변화합|별도 검산)",item)):
        group,field=m.groups()
        pos="5쪽 표 B 검산"
        raw=raw_names("기준금리", "대출평균_금리차")
        period="2015/02~2025/12"
        equation="별도 변화합을 뺀 후 월수로 나누는 검산" if field=="별도 검산" else field+" 집계"
        output="verification.csv; number_check.csv"
    elif (m:=re.fullmatch(r"(.+) 최고 상관 시차",item)):
        name=m.group(1)
        pos="3쪽 그림 3 및 시차 결과"
        raw=raw_names("기준금리",name)
        period="목표월 2015/08~2025/12"
        equation=f"lag['{name}'].idxmax(); 0~6개월 중 최고 양의 상관값 시차"
        output="lag_corr.csv; number_check.csv"
    else:
        raise ValueError(item)
    meta.append({
        "보고서 위치/용도":pos, "노트북 셀 ID":cell, "계산 식/방법":equation,
        "원자료 파일(data/)·계정코드·행":raw, "원자료 열/분석 기간":period, "결과 파일(results/)":output,
    })

out=pd.concat([d,pd.DataFrame(meta)],axis=1)
out.to_csv("evidence/number_trace.csv",index=False,encoding="utf-8-sig")
print("숫자 대조표 행 수:",len(out))

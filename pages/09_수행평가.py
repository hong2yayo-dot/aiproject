
import streamlit as st
import pandas as pd
import plotly.express as px
import folium
import html

from pathlib import Path
from streamlit_folium import st_folium


# ==================================================
# 1. 페이지 설정
# ==================================================

st.set_page_config(
    page_title="철도역 이용객 분석",
    page_icon="🚆",
    layout="wide"
)

# pages 폴더의 상위 폴더
BASE_DIR = Path(__file__).resolve().parent.parent

st.title("🚆 철도역별 이용객 분석")
st.write("철도역별 승하차 인원과 이용객 순위 및 역별 노선 정보를 확인해 보세요.")


# ==================================================
# 2. 데이터 파일 경로
# ==================================================

PASSENGER_FILE = (
    BASE_DIR / "한국철도공사_역별 승하차 현황_20251231.csv"
)

STATION_FILE = BASE_DIR / "station_info.csv"


# ==================================================
# 3. CSV 파일 읽기 함수
# ==================================================

@st.cache_data
def load_csv(file_path):

    encodings = [
        "utf-8-sig",
        "cp949",
        "euc-kr"
    ]

    for encoding in encodings:
        try:
            return pd.read_csv(
                file_path,
                encoding=encoding
            )
        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"CSV 인코딩 오류: {file_path.name}"
    )


# ==================================================
# 4. 파일 존재 여부 확인
# ==================================================

if not PASSENGER_FILE.exists():

    st.error("승하차 데이터 파일을 찾을 수 없습니다.")

    st.write("찾는 폴더:")
    st.code(str(BASE_DIR))

    st.write("필요한 파일:")
    st.code(PASSENGER_FILE.name)

    st.stop()


if not STATION_FILE.exists():

    st.error("역 위치 데이터 파일을 찾을 수 없습니다.")

    st.write("찾는 폴더:")
    st.code(str(BASE_DIR))

    st.write("필요한 파일:")
    st.code("station_info.csv")

    st.stop()


# ==================================================
# 5. CSV 데이터 불러오기
# ==================================================

try:

    passenger_df = load_csv(PASSENGER_FILE)
    location_df = load_csv(STATION_FILE)

except Exception as e:

    st.error(f"CSV 파일을 불러오는 중 오류가 발생했습니다: {e}")
    st.stop()


# ==================================================
# 6. 필요한 컬럼 확인
# ==================================================

required_passenger_columns = [
    "역명",
    "승차인원",
    "하차인원"
]

required_station_columns = [
    "역명",
    "위도",
    "경도",
    "노선",
    "주소"
]

if not set(required_passenger_columns).issubset(passenger_df.columns):

    st.error("승하차 데이터의 컬럼 이름이 올바르지 않습니다.")

    st.write("필요한 컬럼:", required_passenger_columns)
    st.write("현재 컬럼:", list(passenger_df.columns))

    st.stop()


if not set(required_station_columns).issubset(location_df.columns):

    st.error("역 위치 CSV의 컬럼 이름이 올바르지 않습니다.")

    st.write("필요한 컬럼:", required_station_columns)
    st.write("현재 컬럼:", list(location_df.columns))

    st.stop()


# ==================================================
# 7. 데이터 정리
# ==================================================

passenger_df = passenger_df.copy()
location_df = location_df.copy()

# 숫자 데이터 변환
passenger_df["승차인원"] = pd.to_numeric(
    passenger_df["승차인원"],
    errors="coerce"
).fillna(0)

passenger_df["하차인원"] = pd.to_numeric(
    passenger_df["하차인원"],
    errors="coerce"
).fillna(0)

location_df["위도"] = pd.to_numeric(
    location_df["위도"],
    errors="coerce"
)

location_df["경도"] = pd.to_numeric(
    location_df["경도"],
    errors="coerce"
)


# 역 이름 통일 함수
def normalize_station_name(name):

    name = str(name).strip()
    name = name.replace(" ", "")
    name = name.replace("역", "")

    return name


passenger_df["역이름_비교"] = (
    passenger_df["역명"].apply(normalize_station_name)
)

location_df["역이름_비교"] = (
    location_df["역명"].apply(normalize_station_name)
)


# ==================================================
# 8. 역별 승하차 인원 합계
# ==================================================

ranking_df = (
    passenger_df
    .groupby("역이름_비교", as_index=False)
    .agg({
        "승차인원": "sum",
        "하차인원": "sum"
    })
)

# 총 이용객 계산
ranking_df["총이용객"] = (
    ranking_df["승차인원"] +
    ranking_df["하차인원"]
)


# 역 이름 연결
station_names = (
    passenger_df[
        ["역이름_비교", "역명"]
    ]
    .drop_duplicates("역이름_비교")
)

ranking_df = ranking_df.merge(
    station_names,
    on="역이름_비교",
    how="left"
)


# 이용객 순위 계산
ranking_df = ranking_df.sort_values(
    "총이용객",
    ascending=False
).reset_index(drop=True)

ranking_df["순위"] = ranking_df.index + 1


# ==================================================
# 9. 역 위치 및 노선 정보 정리
# ==================================================

location_df = location_df.dropna(
    subset=["위도", "경도"]
).copy()

# 같은 역이 여러 번 있으면 첫 번째 위치 정보를 사용
location_df = location_df.drop_duplicates(
    subset=["역이름_비교"]
)

# 지도에 사용할 열만 선택
station_info = location_df[
    [
        "역이름_비교",
        "역명",
        "위도",
        "경도",
        "노선",
        "주소"
    ]
].copy()

# 이용객 정보와 역 위치 정보 결합
merged_df = pd.merge(
    ranking_df,
    station_info,
    on="역이름_비교",
    how="left",
    suffixes=("", "_위치")
)


# ==================================================
# 10. 이용객 순위 그래프
# ==================================================

st.divider()
st.subheader("📊 철도역별 이용객 순위")

top_count = st.slider(
    "그래프에 표시할 역 개수",
    min_value=5,
    max_value=30,
    value=15
)

top_df = ranking_df.head(top_count).copy()

fig = px.bar(
    top_df.sort_values("총이용객"),
    x="총이용객",
    y="역명",
    orientation="h",
    text="총이용객",
    title=f"철도역 이용객 TOP {top_count}",
    labels={
        "총이용객": "승차 + 하차 인원",
        "역명": "철도역"
    }
)

fig.update_traces(
    marker_color="#FFD700",
    texttemplate="%{text:,.0f}명",
    textposition="outside"
)

fig.update_layout(
    height=650,
    xaxis_tickformat=",",
    yaxis_title="역 이름"
)

st.plotly_chart(
    fig,
    use_container_width=True
)


# ==================================================
# 11. 역 선택 및 상세 이용객 정보
# ==================================================

st.divider()
st.subheader("🔎 역별 상세 이용객 정보")

station_options = ranking_df["역명"].tolist()

selected_station = st.selectbox(
    "확인할 역을 선택하세요.",
    station_options
)

selected_row = ranking_df[
    ranking_df["역명"] == selected_station
].iloc[0]


col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "승차 인원",
        f"{selected_row['승차인원']:,.0f}명"
    )

with col2:

    st.metric(
        "하차 인원",
        f"{selected_row['하차인원']:,.0f}명"
    )

with col3:

    st.metric(
        "총 이용객",
        f"{selected_row['총이용객']:,.0f}명"
    )

st.write(
    f"**이용객 순위: {int(selected_row['순위'])}위**"
)


# ==================================================
# 12. 선택한 역의 노선 및 주소 정보
# ==================================================

selected_location = merged_df[
    merged_df["역이름_비교"]
    ==
    normalize_station_name(selected_station)
]

if not selected_location.empty:

    location_row = selected_location.iloc[0]

    if pd.notna(location_row["위도"]):

        st.markdown("#### 🚉 선택한 역의 노선 정보")

        route = location_row["노선"]
        address = location_row["주소"]

        if pd.notna(route):
            st.write(f"**운행 노선:** {route}")
        else:
            st.write("**운행 노선:** 노선 정보 없음")

        if pd.notna(address):
            st.write(f"**주소:** {address}")

    else:

        st.info(
            "선택한 역의 위치 및 노선 정보가 CSV에 없습니다."
        )


# ==================================================
# 13. 지도에 표시할 역 데이터
# ==================================================

map_df = merged_df[
    (merged_df["위도"] >= 37.30) &
    (merged_df["위도"] <= 37.85) &
    (merged_df["경도"] >= 126.60) &
    (merged_df["경도"] <= 127.30)
].copy()

map_df = map_df.dropna(
    subset=["위도", "경도"]
)


# ==================================================
# 14. 서울 지역 철도역 지도 만들기
# ==================================================

st.divider()
st.subheader("🗺️ 서울 지역 철도역 지도")

st.caption(
    "노란색 별표는 철도역 위치입니다. "
    "별표를 누르면 해당 역의 이용객과 노선 정보를 확인할 수 있습니다."
)

rail_map = folium.Map(
    location=[37.55, 126.98],
    zoom_start=11,
    tiles="OpenStreetMap"
)


# ==================================================
# 15. CSV의 역 위치 및 노선 정보 지도에 표시
# ==================================================

for _, row in map_df.iterrows():

    station_name = str(row["역명"])

    # 선택된 역인지 확인
    is_selected = (
        normalize_station_name(station_name)
        ==
        normalize_station_name(selected_station)
    )

    if is_selected:

        star_size = 42
        star_color = "#FF8C00"

    else:

        star_size = 28
        star_color = "#FFD700"


    # 노선과 주소 정보
    route = row["노선"]
    address = row["주소"]

    if pd.isna(route):
        route = "정보 없음"

    if pd.isna(address):
        address = "정보 없음"

    # HTML에 표시할 문자열 안전하게 처리
    safe_station = html.escape(station_name)
    safe_route = html.escape(str(route))
    safe_address = html.escape(str(address))

    popup_html = f"""
    <div style="width:240px; font-size:13px;">
        <h4>{safe_station}</h4>
        <hr>
        <b>운행 노선:</b><br>
        {safe_route}<br><br>

        <b>주소:</b><br>
        {safe_address}<br><br>

        <b>승차 인원:</b>
        {row['승차인원']:,.0f}명<br>

        <b>하차 인원:</b>
        {row['하차인원']:,.0f}명<br>

        <b>총 이용객:</b>
        {row['총이용객']:,.0f}명<br>

        <b>이용객 순위:</b>
        {int(row['순위'])}위
    </div>
    """

    folium.Marker(
        location=[
            row["위도"],
            row["경도"]
        ],

        popup=folium.Popup(
            popup_html,
            max_width=300
        ),

        tooltip=f"{station_name} | {route}",

        icon=folium.DivIcon(
            html=f"""
            <div style="
                font-size:{star_size}px;
                color:{star_color};
                text-shadow:
                    -2px -2px 2px black,
                    2px 2px 2px black;
                text-align:center;
                width:45px;
                height:45px;
                line-height:45px;
            ">
                ★
            </div>
            """,

            icon_size=(45, 45),
            icon_anchor=(22, 22)
        )

    ).add_to(rail_map)


# ==================================================
# 16. 지도 범례
# ==================================================

legend_html = """
<div style="
    position: fixed;
    bottom: 30px;
    left: 30px;
    width: 155px;
    background-color: white;
    border: 2px solid grey;
    z-index: 9999;
    font-size: 14px;
    padding: 10px;
">
<b>지도 범례</b><br>
<span style="color:#FF8C00;">★</span> 선택한 역<br>
<span style="color:#FFD700;">★</span> 일반 역
</div>
"""

rail_map.get_root().html.add_child(
    folium.Element(legend_html)
)


# ==================================================
# 17. 지도 출력
# ==================================================

st_folium(
    rail_map,
    width=None,
    height=650,
    key="railway_map"
)


st.caption(
    f"지도에 표시된 역: {len(map_df)}개"
)


# ==================================================
# 18. 전체 이용객 순위표
# ==================================================

st.divider()
st.subheader("📋 전체 철도역 이용객 순위표")

display_df = ranking_df[
    [
        "순위",
        "역명",
        "승차인원",
        "하차인원",
        "총이용객"
    ]
].copy()

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)


# ==================================================
# 19. 자료 출처
# ==================================================

st.divider()

st.caption(
    "승하차 자료: 한국철도공사 역별 승하차 현황"
)

st.caption(
    "역 위치 및 노선 자료: station_info.csv"
)

st.caption(
    "지도 바탕 자료: OpenStreetMap"
)

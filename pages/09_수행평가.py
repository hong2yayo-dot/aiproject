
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

BASE_DIR = Path(__file__).resolve().parent.parent

st.title("🚆 철도역별 이용객 분석")
st.write("철도역별 승하차 인원과 이용객 순위 및 전국 철도역 위치를 확인해 보세요.")


# ==================================================
# 2. CSV 파일 경로
# ==================================================

PASSENGER_FILE = BASE_DIR / "한국철도공사_역별 승하차 현황_20251231.csv"
STATION_FILE = BASE_DIR / "station_info.csv"


# ==================================================
# 3. CSV 파일 읽기
# ==================================================

@st.cache_data
def load_csv(file_path):

    encodings = ["utf-8-sig", "cp949", "euc-kr"]

    for encoding in encodings:
        try:
            return pd.read_csv(file_path, encoding=encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError("CSV 인코딩 오류")


if not PASSENGER_FILE.exists():
    st.error(f"승하차 데이터 파일을 찾을 수 없습니다: {PASSENGER_FILE}")
    st.stop()

if not STATION_FILE.exists():
    st.error(f"역 위치 데이터 파일을 찾을 수 없습니다: {STATION_FILE}")
    st.stop()


try:
    passenger_df = load_csv(PASSENGER_FILE)
    location_df = load_csv(STATION_FILE)

except Exception as e:
    st.error(f"CSV 파일 오류: {e}")
    st.stop()


# ==================================================
# 4. 필요한 컬럼 확인
# ==================================================

required_passenger_columns = [
    "역명", "승차인원", "하차인원"
]

required_station_columns = [
    "역명", "위도", "경도", "노선", "주소"
]

if not set(required_passenger_columns).issubset(passenger_df.columns):
    st.error("승하차 데이터의 컬럼 이름을 확인해 주세요.")
    st.write(list(passenger_df.columns))
    st.stop()

if not set(required_station_columns).issubset(location_df.columns):
    st.error("역 위치 CSV의 컬럼 이름을 확인해 주세요.")
    st.write(list(location_df.columns))
    st.stop()


# ==================================================
# 5. 데이터 정리
# ==================================================

passenger_df = passenger_df.copy()
location_df = location_df.copy()

passenger_df["승차인원"] = pd.to_numeric(
    passenger_df["승차인원"], errors="coerce"
).fillna(0)

passenger_df["하차인원"] = pd.to_numeric(
    passenger_df["하차인원"], errors="coerce"
).fillna(0)

location_df["위도"] = pd.to_numeric(
    location_df["위도"], errors="coerce"
)

location_df["경도"] = pd.to_numeric(
    location_df["경도"], errors="coerce"
)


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
# 6. 역별 이용객 합계
# ==================================================

ranking_df = (
    passenger_df
    .groupby("역이름_비교", as_index=False)
    .agg({
        "승차인원": "sum",
        "하차인원": "sum"
    })
)

ranking_df["총이용객"] = (
    ranking_df["승차인원"] + ranking_df["하차인원"]
)

station_names = (
    passenger_df[["역이름_비교", "역명"]]
    .drop_duplicates("역이름_비교")
)

ranking_df = ranking_df.merge(
    station_names,
    on="역이름_비교",
    how="left"
)

ranking_df = ranking_df.sort_values(
    "총이용객",
    ascending=False
).reset_index(drop=True)

ranking_df["순위"] = ranking_df.index + 1


# ==================================================
# 7. 역 위치 및 노선 정보 결합
# ==================================================

location_df = location_df.dropna(
    subset=["위도", "경도"]
).copy()

location_df = location_df.drop_duplicates(
    subset=["역이름_비교"]
)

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

merged_df = pd.merge(
    ranking_df,
    station_info,
    on="역이름_비교",
    how="left",
    suffixes=("", "_위치")
)


# ==================================================
# 8. 철도역 이용객 순위 그래프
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

st.plotly_chart(fig, use_container_width=True)


# ==================================================
# 9. 역 선택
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


# ==================================================
# 10. 선택한 역 이용객 정보
# ==================================================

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
# 11. 선택한 역 위치 정보
# ==================================================

selected_location = merged_df[
    merged_df["역이름_비교"] ==
    normalize_station_name(selected_station)
].dropna(subset=["위도", "경도"])

selected_map_row = None

if not selected_location.empty:

    selected_map_row = selected_location.iloc[0]

    st.markdown("#### 🚉 선택한 역의 노선 정보")

    route = selected_map_row["노선"]
    address = selected_map_row["주소"]

    if pd.notna(route):
        st.write(f"**운행 노선:** {route}")
    else:
        st.write("**운행 노선:** 정보 없음")

    if pd.notna(address):
        st.write(f"**주소:** {address}")
    else:
        st.write("**주소:** 정보 없음")

else:
    st.warning(
        "선택한 역의 위치 정보가 station_info.csv에 없습니다."
    )


# ==================================================
# 12. 전국 철도역 지도 데이터
# ==================================================

# 기존 서울 좌표 제한을 완전히 삭제!
# 위도와 경도가 존재하는 모든 역을 사용한다.

map_df = merged_df.dropna(
    subset=["위도", "경도"]
).copy()


# ==================================================
# 13. 전국 철도역 지도
# ==================================================

st.divider()
st.subheader("🗺️ 전국 철도역 위치 지도")

st.caption(
    "주황색 별표는 선택한 역이고, "
    "노란색 별표는 다른 철도역입니다. "
    "별표를 클릭하면 해당 역의 상세 정보를 확인할 수 있습니다."
)


# ==================================================
# 14. 지도 중심 자동 설정
# ==================================================

if selected_map_row is not None:

    # 선택한 역의 위도와 경도를 지도 중심으로 설정
    map_center = [
        float(selected_map_row["위도"]),
        float(selected_map_row["경도"])
    ]

    # 선택한 역을 자세히 볼 수 있도록 확대
    zoom_level = 13

else:

    # 위치 정보가 없으면 전국 중심으로 설정
    map_center = [
        36.5,
        127.8
    ]

    zoom_level = 7


rail_map = folium.Map(
    location=map_center,
    zoom_start=zoom_level,
    tiles="OpenStreetMap"
)


# ==================================================
# 15. 전국 철도역 마커 표시
# ==================================================

for _, row in map_df.iterrows():

    station_name = str(row["역명"])

    is_selected = (
        normalize_station_name(station_name)
        ==
        normalize_station_name(selected_station)
    )

    if is_selected:
        star_size = 42
        star_color = "#FF4500"
    else:
        star_size = 25
        star_color = "#FFD700"

    route = row["노선"]
    address = row["주소"]

    if pd.isna(route):
        route = "정보 없음"

    if pd.isna(address):
        address = "정보 없음"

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
            float(row["위도"]),
            float(row["경도"])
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
    <span style="color:#FF4500;">★</span> 선택한 역<br>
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
    key=f"railway_map_{normalize_station_name(selected_station)}"
)

st.caption(
    f"지도에 표시된 전국 철도역: {len(map_df)}개"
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

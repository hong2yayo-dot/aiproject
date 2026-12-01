
import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="우리 동네 3일 날씨 예보",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")
NOW = datetime.now(KST)
TODAY = NOW.date()

st.markdown("""
<style>
.stApp {
    background-color: #F2FAFF;
}
h1, h2, h3 {
    color: #176B9B;
}
.weather-card {
    background-color: white;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #D6EEFA;
    margin-bottom: 12px;
}
.info-card {
    background-color: #E3F4FF;
    padding: 18px;
    border-radius: 12px;
    text-align: center;
}
div[data-testid="stMetric"] {
    background-color: white;
    padding: 15px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 2. 지역별 기상청 격자 좌표
# nx = X 좌표 / ny = Y 좌표
# 각 지역의 대표 지점 좌표
# ==========================================

REGIONS = {
    "서울특별시": {
        "종로구": (60, 127),
        "중구": (60, 127),
        "용산구": (60, 126),
        "성동구": (61, 127),
        "광진구": (62, 126),
        "동대문구": (61, 127),
        "중랑구": (62, 128),
        "성북구": (61, 127),
        "강북구": (61, 128),
        "도봉구": (61, 129),
        "노원구": (61, 129),
        "은평구": (59, 127),
        "서대문구": (59, 127),
        "마포구": (59, 127),
        "양천구": (58, 126),
        "강서구": (58, 126),
        "구로구": (58, 125),
        "금천구": (59, 124),
        "영등포구": (58, 126),
        "동작구": (59, 125),
        "관악구": (59, 125),
        "서초구": (61, 125),
        "강남구": (61, 126),
        "송파구": (62, 126),
        "강동구": (62, 126)
    },

    "부산광역시": {
        "중구": (98, 76),
        "서구": (97, 74),
        "동구": (98, 75),
        "영도구": (98, 74),
        "부산진구": (97, 75),
        "동래구": (98, 77),
        "남구": (98, 75),
        "북구": (96, 77),
        "해운대구": (99, 75),
        "사하구": (96, 74),
        "금정구": (98, 78),
        "강서구": (96, 76),
        "연제구": (98, 76),
        "수영구": (99, 75),
        "사상구": (96, 75),
        "기장군": (100, 77)
    },

    "대구광역시": {
        "중구": (89, 90),
        "동구": (90, 91),
        "서구": (88, 90),
        "남구": (89, 89),
        "북구": (89, 91),
        "수성구": (89, 90),
        "달서구": (87, 88),
        "달성군": (86, 88),
        "군위군": (89, 99)
    },

    "인천광역시": {
        "중구": (54, 125),
        "동구": (55, 125),
        "미추홀구": (54, 124),
        "연수구": (55, 123),
        "남동구": (56, 124),
        "부평구": (55, 125),
        "계양구": (56, 126),
        "서구": (55, 126),
        "강화군": (51, 130),
        "옹진군": (54, 124)
    },

    "광주광역시": {
        "동구": (60, 74),
        "서구": (59, 74),
        "남구": (59, 73),
        "북구": (59, 75),
        "광산구": (57, 74)
    },

    "대전광역시": {
        "동구": (68, 100),
        "중구": (67, 100),
        "서구": (67, 100),
        "유성구": (67, 101),
        "대덕구": (68, 100)
    },

    "울산광역시": {
        "중구": (102, 84),
        "남구": (102, 84),
        "동구": (104, 83),
        "북구": (103, 85),
        "울주군": (101, 82)
    },

    "세종특별자치시": {
        "세종시": (66, 103)
    },

    "경기도": {
        "수원시": (60, 121),
        "성남시": (62, 123),
        "의정부시": (61, 130),
        "안양시": (59, 123),
        "부천시": (57, 125),
        "광명시": (58, 125),
        "평택시": (62, 114),
        "동두천시": (61, 134),
        "안산시": (58, 121),
        "고양시": (57, 128),
        "과천시": (60, 124),
        "구리시": (62, 127),
        "남양주시": (64, 128),
        "오산시": (62, 118),
        "시흥시": (57, 123),
        "군포시": (59, 122),
        "의왕시": (60, 122),
        "하남시": (64, 126),
        "용인시": (64, 119),
        "파주시": (56, 131),
        "이천시": (68, 121),
        "안성시": (65, 115),
        "김포시": (55, 128),
        "화성시": (57, 119),
        "광주시": (65, 123),
        "양주시": (61, 131),
        "포천시": (64, 134),
        "여주시": (71, 121),
        "연천군": (61, 138),
        "가평군": (69, 133),
        "양평군": (69, 125)
    },

    "강원특별자치도": {
        "춘천시": (73, 134),
        "원주시": (76, 122),
        "강릉시": (92, 131),
        "동해시": (97, 127),
        "태백시": (95, 119),
        "속초시": (87, 141),
        "삼척시": (98, 125),
        "홍천군": (75, 130),
        "횡성군": (77, 125),
        "영월군": (86, 119),
        "평창군": (84, 123),
        "정선군": (89, 123),
        "철원군": (65, 139),
        "화천군": (72, 139),
        "양구군": (77, 139),
        "인제군": (80, 138),
        "고성군": (85, 145),
        "양양군": (88, 138)
    },

    "충청북도": {
        "청주시": (69, 106),
        "충주시": (76, 114),
        "제천시": (81, 118),
        "보은군": (73, 103),
        "옥천군": (71, 99),
        "영동군": (74, 97),
        "증평군": (71, 110),
        "진천군": (68, 111),
        "괴산군": (74, 111),
        "음성군": (72, 113),
        "단양군": (84, 115)
    },

    "충청남도": {
        "천안시": (63, 110),
        "공주시": (63, 102),
        "보령시": (54, 100),
        "아산시": (60, 110),
        "서산시": (51, 110),
        "논산시": (62, 97),
        "계룡시": (65, 99),
        "당진시": (54, 112),
        "금산군": (69, 95),
        "부여군": (59, 99),
        "서천군": (55, 94),
        "청양군": (57, 103),
        "홍성군": (55, 106),
        "예산군": (58, 107),
        "태안군": (48, 109)
    },

    "전북특별자치도": {
        "전주시": (63, 89),
        "군산시": (56, 92),
        "익산시": (60, 91),
        "정읍시": (58, 83),
        "남원시": (68, 80),
        "김제시": (59, 88),
        "완주군": (63, 89),
        "진안군": (68, 88),
        "무주군": (72, 93),
        "장수군": (70, 85),
        "임실군": (66, 84),
        "순창군": (63, 79),
        "고창군": (56, 80),
        "부안군": (56, 87)
    },

    "전라남도": {
        "목포시": (50, 67),
        "여수시": (73, 66),
        "순천시": (70, 70),
        "나주시": (56, 71),
        "광양시": (73, 70),
        "담양군": (61, 78),
        "곡성군": (66, 77),
        "구례군": (69, 75),
        "고흥군": (66, 62),
        "보성군": (62, 66),
        "화순군": (61, 72),
        "장흥군": (59, 64),
        "강진군": (57, 63),
        "해남군": (54, 61),
        "영암군": (56, 66),
        "무안군": (52, 71),
        "함평군": (52, 72),
        "영광군": (52, 77),
        "장성군": (57, 77),
        "완도군": (57, 56),
        "진도군": (48, 59),
        "신안군": (50, 66)
    },

    "경상북도": {
        "포항시": (102, 94),
        "경주시": (100, 91),
        "김천시": (80, 96),
        "안동시": (91, 106),
        "구미시": (84, 96),
        "영주시": (89, 111),
        "영천시": (95, 93),
        "상주시": (81, 102),
        "문경시": (81, 106),
        "경산시": (91, 90),
        "의성군": (90, 101),
        "청송군": (96, 103),
        "영양군": (97, 108),
        "영덕군": (102, 103),
        "청도군": (91, 86),
        "고령군": (83, 87),
        "성주군": (83, 91),
        "칠곡군": (85, 93),
        "예천군": (86, 107),
        "봉화군": (90, 113),
        "울진군": (102, 115),
        "울릉군": (127, 127)
    },

    "경상남도": {
        "창원시": (90, 77),
        "진주시": (81, 75),
        "통영시": (87, 68),
        "사천시": (80, 71),
        "김해시": (95, 77),
        "밀양시": (92, 83),
        "거제시": (90, 69),
        "양산시": (97, 79),
        "의령군": (83, 78),
        "함안군": (86, 77),
        "창녕군": (87, 83),
        "고성군": (85, 71),
        "남해군": (77, 68),
        "하동군": (74, 73),
        "산청군": (76, 80),
        "함양군": (74, 82),
        "거창군": (77, 86),
        "합천군": (81, 84)
    },

    "제주특별자치도": {
        "제주시": (53, 38),
        "서귀포시": (53, 33)
    }
}


# ==========================================
# 3. 기상청 API 호출
# ==========================================

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)

@st.cache_data(ttl=1800)
def get_weather(api_key, base_date, base_time, nx, ny):

    params = {
        "serviceKey": unquote(api_key),
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    result = response.json()["response"]

    header = result["header"]

    if header["resultCode"] != "00":
        raise ValueError(header.get("resultMsg", "기상청 API 오류"))

    items = result["body"]["items"]["item"]

    return pd.DataFrame(items)


# ==========================================
# 4. 가장 최근 발표 시각 계산
# ==========================================

BASE_TIMES = [
    "0200", "0500", "0800", "1100",
    "1400", "1700", "2000", "2300"
]

def get_latest_base(target_time=None):

    if target_time is None:
        target_time = NOW

    candidates = []

    for day_offset in [-1, 0]:
        d = target_time.date() + timedelta(days=day_offset)

        for bt in BASE_TIMES:
            dt = datetime.strptime(
                d.strftime("%Y%m%d") + bt,
                "%Y%m%d%H%M"
            ).replace(tzinfo=KST)

            if dt + timedelta(minutes=10) <= target_time:
                candidates.append((dt, d.strftime("%Y%m%d"), bt))

    if not candidates:
        raise ValueError("사용할 수 있는 예보 발표 시각이 없습니다.")

    return max(candidates, key=lambda x: x[0])[1:]


# ==========================================
# 5. 예보 데이터 정리
# ==========================================

def prepare_weather(df):

    df = df.copy()

    df["fcstValue"] = pd.to_numeric(
        df["fcstValue"],
        errors="coerce"
    )

    df["datetime"] = pd.to_datetime(
        df["fcstDate"] + df["fcstTime"],
        format="%Y%m%d%H%M"
    )

    return df


def get_value(df, category, target):

    rows = df[
        (df["category"] == category) &
        (df["datetime"] == target)
    ]

    if rows.empty:
        return None

    return rows.iloc[0]["fcstValue"]


def get_weather_icon(pty, sky):

    if pty is not None and pty > 0:
        pty = int(pty)

        icons = {
            1: "🌧️",
            2: "🌨️",
            3: "❄️",
            4: "🌦️",
            5: "🌦️",
            6: "🌨️",
            7: "❄️"
        }

        return icons.get(pty, "🌧️")

    if sky is None:
        return "🌤️"

    sky = int(sky)

    if sky == 1:
        return "☀️"
    elif sky == 3:
        return "🌤️"
    elif sky == 4:
        return "☁️"

    return "🌤️"


def get_weather_text(pty, sky):

    if pty is not None and pty > 0:

        names = {
            1: "비",
            2: "비/눈",
            3: "눈",
            4: "소나기",
            5: "빗방울",
            6: "빗방울/눈날림",
            7: "눈날림"
        }

        return names.get(int(pty), "강수")

    if sky is None:
        return "정보 없음"

    names = {
        1: "맑음",
        3: "구름 많음",
        4: "흐림"
    }

    return names.get(int(sky), "정보 없음")


# ==========================================
# 6. 3일 예보 데이터 만들기
# ==========================================

def make_forecast(api_key, nx, ny):

    base_date, base_time = get_latest_base()

    # 가장 최근 발표된 예보
    latest = get_weather(
        api_key, base_date, base_time, nx, ny
    )

    latest = prepare_weather(latest)

    # 오늘 이미 지난 시간대는 해당 시간 이전의
    # 발표 자료를 추가로 조회하여 보완
    historical = []

    for hour in [6, 12, 18]:

        target = datetime.combine(
            TODAY,
            datetime.min.time(),
            tzinfo=KST
        ).replace(hour=hour)

        if target < NOW:

            old_date, old_time = get_latest_base(target)

            try:
                old_df = get_weather(
                    api_key, old_date, old_time, nx, ny
                )

                historical.append(prepare_weather(old_df))

            except Exception:
                pass

    if historical:
        old_all = pd.concat(historical, ignore_index=True)

        old_all = old_all.drop_duplicates(
            subset=["fcstDate", "fcstTime", "category"],
            keep="last"
        )

        latest = pd.concat(
            [old_all, latest],
            ignore_index=True
        )

        latest = latest.drop_duplicates(
            subset=["fcstDate", "fcstTime", "category"],
            keep="last"
        )

    latest = latest.sort_values("datetime")

    result = []

    for day_offset in range(3):

        day = TODAY + timedelta(days=day_offset)
        day_data = latest[
            latest["fcstDate"] == day.strftime("%Y%m%d")
        ]

        for label, hour in [
            ("아침", 6),
            ("정오", 12),
            ("저녁", 18)
        ]:

            target = datetime.combine(
                day,
                datetime.min.time()
            ).replace(hour=hour)

            # 시간대별로 가장 가까운 예보를 찾음
            start_hour = hour - 1
            end_hour = hour + 2

            candidates = day_data[
                (day_data["datetime"].dt.hour >= start_hour) &
                (day_data["datetime"].dt.hour <= end_hour)
            ]

            if candidates.empty:
                candidates = day_data[
                    day_data["datetime"].dt.hour == hour
                ]

            if candidates.empty:
                result.append({
                    "날짜": day.strftime("%m/%d"),
                    "시간대": label,
                    "날씨": "정보 없음",
                    "기온": None,
                    "강수확률": None,
                    "하늘상태": "정보 없음",
                    "풍속": None
                })
                continue

            # 목표 시간과 가장 가까운 예보 시각 선택
            forecast_times = candidates["datetime"].drop_duplicates()

            selected_time = min(
                forecast_times,
                key=lambda x: abs(
                    (x - target).total_seconds()
                )
            )

            tmp = get_value(
                latest, "TMP", selected_time
            )

            pop = get_value(
                latest, "POP", selected_time
            )

            sky = get_value(
                latest, "SKY", selected_time
            )

            pty = get_value(
                latest, "PTY", selected_time
            )

            wsd = get_value(
                latest, "WSD", selected_time
            )

            result.append({
                "날짜": day.strftime("%m/%d"),
                "시간대": label,
                "날씨": get_weather_icon(pty, sky),
                "기온": tmp,
                "강수확률": pop,
                "하늘상태": get_weather_text(pty, sky),
                "풍속": wsd
            })

    return latest, pd.DataFrame(result)


# ==========================================
# 7. 옷차림 추천
# ==========================================

def recommend_clothes(min_temp, max_temp, rainy):

    if min_temp is None or max_temp is None:
        return "기온 정보가 부족해 옷차림을 추천하기 어렵습니다."

    avg = (min_temp + max_temp) / 2

    if avg <= 0:
        message = "두꺼운 겨울 외투와 따뜻한 옷을 추천해요."
    elif avg <= 5:
        message = "패딩이나 두꺼운 코트, 목도리를 추천해요."
    elif avg <= 12:
        message = "코트나 두꺼운 재킷을 추천해요."
    elif avg <= 17:
        message = "가벼운 재킷이나 카디건을 추천해요."
    elif avg <= 22:
        message = "긴팔 옷이나 얇은 겉옷을 추천해요."
    elif avg <= 27:
        message = "얇은 긴팔이나 반팔 옷을 추천해요."
    else:
        message = "시원하고 통풍이 잘되는 옷을 추천해요."

    if rainy:
        message += " 비에 대비해 우산도 챙기세요."

    return message


# ==========================================
# 8. 화면 제목
# ==========================================

st.title("🌤️ 우리 동네 3일 날씨 예보")

st.markdown("""
선택한 지역의 오늘부터 3일간 날씨를 확인해 보세요!

기상청 단기예보 데이터를 활용한 지역별 날씨 정보입니다.
""")

st.divider()


# ==========================================
# 9. 지역 선택
# ==========================================

st.subheader("📍 지역 선택")

col1, col2 = st.columns(2)

with col1:
    province = st.selectbox(
        "시·도 선택",
        list(REGIONS.keys())
    )

with col2:
    city = st.selectbox(
        "시·군·구 선택",
        list(REGIONS[province].keys())
    )

nx, ny = REGIONS[province][city]

st.caption(
    f"선택 지역: {province} {city} / "
    f"기상청 격자 좌표: ({nx}, {ny})"
)

# ==========================================
# 10. 날씨 조회 버튼
# ==========================================

if st.button("🌤️ 날씨 예보 확인하기", type="primary"):

    try:

        api_key = st.secrets["kma_api"]

        with st.spinner("기상청 날씨 정보를 불러오는 중입니다..."):

            weather_data, forecast_df = make_forecast(
                api_key, nx, ny
            )

        st.session_state["weather_data"] = weather_data
        st.session_state["forecast_df"] = forecast_df
        st.session_state["selected_region"] = (
            province + " " + city
        )

        st.success("날씨 정보를 불러왔습니다!")

    except KeyError:

        st.error(
            "Streamlit Secrets에 kma_api가 등록되어 있는지 확인해 주세요."
        )

    except requests.exceptions.Timeout:

        st.error("기상청 서버 응답 시간이 초과되었습니다. 잠시 후 다시 시도해 주세요.")

    except requests.exceptions.RequestException as e:

        st.error(f"API 연결 오류가 발생했습니다: {e}")

    except Exception as e:

        st.error(f"날씨 정보를 불러오지 못했습니다: {e}")


# ==========================================
# 11. 날씨 결과 표시
# ==========================================

if "forecast_df" in st.session_state:

    weather_data = st.session_state["weather_data"]
    forecast_df = st.session_state["forecast_df"]

    st.divider()

    st.subheader(
        "📍 " + st.session_state["selected_region"]
    )

    today_df = forecast_df[
        forecast_df["날짜"] == TODAY.strftime("%m/%d")
    ]

    temps = pd.to_numeric(
        today_df["기온"], errors="coerce"
    ).dropna()

    if not temps.empty:

        min_temp = temps.min()
        max_temp = temps.max()

    else:
        min_temp = None
        max_temp = None

    # 오늘 강수 가능성
    rain_values = pd.to_numeric(
        today_df["강수확률"], errors="coerce"
    ).dropna()

    rainy = (
        not rain_values.empty and rain_values.max() >= 50
    )

    # ======================================
    # 오늘 날씨 요약
    # ======================================

    st.subheader("☀️ 오늘의 날씨 요약")

    if not temps.empty:

        if max_temp - min_temp >= 10:
            summary = "일교차가 큰 날씨예요. 겉옷을 준비하세요."
        elif rainy:
            summary = "비가 내릴 가능성이 있어요. 우산을 준비하세요."
        elif max_temp >= 28:
            summary = "기온이 높은 날씨예요. 더위에 유의하세요."
        elif min_temp <= 5:
            summary = "기온이 낮은 날씨예요. 따뜻하게 입으세요."
        else:
            summary = "오늘의 기온을 확인하고 외출 계획을 세워 보세요."

        st.markdown(
            f"""
            <div class="weather-card">
                <h3>🌤️ 오늘의 날씨</h3>
                <h2>{summary}</h2>
                <p>{st.session_state["selected_region"]}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    else:
        st.info("오늘의 기온 예보를 확인할 수 없습니다.")

    # ======================================
    # 최고 / 최저 기온
    # ======================================

    st.subheader("🌡️ 오늘의 최고기온과 최저기온")

    c1, c2 = st.columns(2)

    with c1:
        st.metric(
            "🔺 최고기온",
            f"{max_temp:.1f} ℃" if max_temp is not None else "정보 없음"
        )

    with c2:
        st.metric(
            "🔻 최저기온",
            f"{min_temp:.1f} ℃" if min_temp is not None else "정보 없음"
        )

    st.caption(
        "기상청에서 제공된 예보 기온을 기준으로 계산한 값입니다."
    )

    # ======================================
    # 옷차림 추천
    # ======================================

    st.subheader("👕 오늘의 옷차림 추천")

    clothes = recommend_clothes(
        min_temp, max_temp, rainy
    )

    st.markdown(
        f"""
        <div class="weather-card">
            <h3>👔 옷차림 안내</h3>
            <h4>{clothes}</h4>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ======================================
    # 3일 예보 표
    # ======================================

    st.divider()

    st.subheader("📅 3일간 시간대별 기상예보")

    display_df = forecast_df.copy()

    display_df["기온"] = display_df["기온"].apply(
        lambda x: f"{x:.1f}℃" if pd.notna(x) else "정보 없음"
    )

    display_df["강수확률"] = display_df["강수확률"].apply(
        lambda x: f"{x:.0f}%" if pd.notna(x) else "정보 없음"
    )

    display_df["풍속"] = display_df["풍속"].apply(
        lambda x: f"{x:.1f} m/s" if pd.notna(x) else "정보 없음"
    )

    display_df = display_df[
        [
            "날짜",
            "시간대",
            "날씨",
            "기온",
            "강수확률",
            "하늘상태",
            "풍속"
        ]
    ]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "아침은 06시, 정오는 12시, 저녁은 18시를 기준으로 "
        "가까운 시간대의 예보를 표시합니다. "
        "해당 시간대의 예보가 없으면 정보 없음으로 표시합니다."
    )

    # ======================================
    # 기온 변화 그래프
    # ======================================

    st.subheader("📈 3일간 기온 변화")

    chart_df = forecast_df.copy()

    chart_df["기온"] = pd.to_numeric(
        chart_df["기온"], errors="coerce"
    )

    chart_df["날짜와 시간"] = (
        chart_df["날짜"] + " " + chart_df["시간대"]
    )

    chart_df = chart_df.dropna(subset=["기온"])

    if not chart_df.empty:

        chart_df["구분"] = chart_df["날짜"]

        st.line_chart(
            chart_df,
            x="날짜와 시간",
            y="기온",
            color="구분",
            use_container_width=True
        )

    else:
        st.info("그래프를 표시할 기온 데이터가 없습니다.")

    # ======================================
    # 미세먼지 / 초미세먼지
    # ======================================

    st.divider()

    st.subheader("🌫️ 미세먼지 및 초미세먼지")

    air1, air2 = st.columns(2)

    with air1:
        st.markdown(
            """
            <div class="info-card">
                <h3>미세먼지 (PM10)</h3>
                <h2>🔑</h2>
                <p>에어코리아 API 필요</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with air2:
        st.markdown(
            """
            <div class="info-card">
                <h3>초미세먼지 (PM2.5)</h3>
                <h2>🔑</h2>
                <p>에어코리아 API 필요</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    # ======================================
    # 자외선 지수
    # ======================================

    st.subheader("☀️ 자외선 지수")

    st.markdown(
        """
        <div class="info-card">
            <h2>🔑</h2>
            <h3>자외선 지수 정보</h3>
            <p>기상청 생활기상지수 API 신청이 필요합니다.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ======================================
    # 출처
    # ======================================

    st.divider()

    st.caption(
        "자료 출처: 기상청 단기예보 조회서비스 "
        "| 지역별 대표 격자 좌표 사용"
    )

else:

    st.info(
        "시·도와 시·군·구를 선택한 다음 "
        "'날씨 예보 확인하기' 버튼을 눌러 주세요."
    )


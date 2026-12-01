
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# -----------------------------
# 기본 설정
# -----------------------------
st.set_page_config(
    page_title="포근한 날씨 예보",
    page_icon="🌷",
    layout="centered"
)

KST = ZoneInfo("Asia/Seoul")
API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)

# 주요 도시 기상청 격자 좌표
CITIES = {
    "서울": (60, 127),
    "부산": (98, 76),
    "대구": (89, 90),
    "인천": (55, 124),
    "광주": (58, 74),
    "대전": (67, 100),
    "울산": (102, 84),
    "세종": (66, 103),
    "수원": (60, 121),
    "춘천": (73, 134),
    "청주": (69, 106),
    "전주": (63, 89),
    "목포": (50, 67),
    "포항": (102, 94),
    "창원": (90, 77),
    "제주": (52, 38),
    "강릉": (92, 131)
}

# -----------------------------
# 파스텔 디자인
# -----------------------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        180deg, #fff0f6 0%, #edf5ff 55%, #f5efff 100%
    );
}

.main .block-container {
    max-width: 780px;
    padding-top: 2rem;
}

h1, h2, h3, p {
    color: #55516b;
}

.weather-card {
    background: rgba(255,255,255,0.88);
    border: 1px solid #eadff5;
    border-radius: 20px;
    padding: 18px;
    margin: 12px 0;
    box-shadow: 0 5px 15px rgba(150,130,180,0.08);
}

.weather-title {
    color: #8b78b7;
    font-size: 20px;
    font-weight: bold;
    margin-bottom: 12px;
}

.weather-temp {
    color: #6c83b8;
    font-size: 32px;
    font-weight: bold;
}

.weather-info {
    color: #77738c;
    font-size: 14px;
    line-height: 2;
}

.stSelectbox label {
    color: #8272a9;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# 기상청 발표 시각 계산
# -----------------------------
def get_base_times():
    now = datetime.now(KST)

    # 발표 시각 및 일반적인 자료 제공 지연 고려
    available_time = now - timedelta(minutes=10)

    times = ["0200", "0500", "0800", "1100",
             "1400", "1700", "2000", "2300"]

    candidates = []

    for day_offset in range(2):
        day = now.date() - timedelta(days=day_offset)

        for t in reversed(times):
            hour = int(t[:2])
            base_dt = datetime(
                day.year, day.month, day.day,
                hour, 0, tzinfo=KST
            )

            if base_dt <= available_time:
                candidates.append(
                    (day.strftime("%Y%m%d"), t)
                )

    return candidates


# -----------------------------
# 기상청 API 요청
# -----------------------------
@st.cache_data(ttl=600)
def get_weather(city):
    api_key = str(st.secrets["kma_api"]).strip()
    api_key = unquote(api_key)

    nx, ny = CITIES[city]

    for base_date, base_time in get_base_times():
        params = {
            "serviceKey": api_key,
            "pageNo": 1,
            "numOfRows": 1000,
            "dataType": "JSON",
            "base_date": base_date,
            "base_time": base_time,
            "nx": nx,
            "ny": ny
        }

        try:
            response = requests.get(
                API_URL,
                params=params,
                timeout=20
            )
            response.raise_for_status()
            data = response.json()

            header = data.get("response", {}).get("header", {})

            if header.get("resultCode") != "00":
                continue

            items = (
                data.get("response", {})
                .get("body", {})
                .get("items", {})
                .get("item", [])
            )

            if items:
                return items

        except (requests.RequestException, ValueError):
            continue

    raise Exception(
        "기상청 예보 데이터를 가져오지 못했습니다. "
        "API 키와 서비스 승인 상태를 확인해 주세요."
    )


# -----------------------------
# 날씨 정보 변환
# -----------------------------
def weather_status(sky, pty):
    pty = str(pty)
    sky = str(sky)

    if pty == "1":
        return "🌧️", "비"
    elif pty == "2":
        return "🌨️", "비/눈"
    elif pty == "3":
        return "❄️", "눈"
    elif pty == "4":
        return "🌦️", "소나기"
    elif pty == "5":
        return "🌦️", "빗방울"
    elif pty == "6":
        return "🌨️", "빗방울/눈날림"
    elif pty == "7":
        return "❄️", "눈날림"

    if sky == "1":
        return "☀️", "맑음"
    elif sky == "3":
        return "⛅", "구름 많음"
    elif sky == "4":
        return "☁️", "흐림"

    return "🌤️", "정보 없음"


def rain_text(value):
    value = str(value)

    if value in ["강수없음", "0", ""]:
        return "없음"
    return value


# -----------------------------
# 화면 제목
# -----------------------------
st.markdown(
    "<h1 style='text-align:center;'>🌷 포근한 날씨 예보</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center;'>"
    "오늘부터 3일간의 날씨를 확인해 보세요 ☁️"
    "</p>",
    unsafe_allow_html=True
)

st.markdown("---")

# -----------------------------
# 지역 선택
# -----------------------------
city = st.selectbox(
    "📍 날씨를 확인할 지역을 선택해 주세요",
    list(CITIES.keys())
)

# -----------------------------
# 예보 데이터 가져오기
# -----------------------------
try:
    with st.spinner("날씨 정보를 불러오는 중이에요 ☁️"):
        items = get_weather(city)

    # 예보 데이터 정리
    weather_data = {}

    for item in items:
        key = (
            item["fcstDate"],
            item["fcstTime"]
        )

        if key not in weather_data:
            weather_data[key] = {}

        weather_data[key][item["category"]] = item["fcstValue"]

    st.success(f"🌸 {city} 지역의 기상예보입니다.")

    # -----------------------------
    # 오늘부터 3일간 표시
    # -----------------------------
    today = datetime.now(KST).date()

    time_slots = [
        ("아침", "0900"),
        ("정오", "1200"),
        ("저녁", "1800")
    ]

    for day_offset in range(3):
        target_date = today + timedelta(days=day_offset)
        date_key = target_date.strftime("%Y%m%d")

        st.markdown(
            f"<div class='weather-title'>"
            f"📅 {target_date.strftime('%m월 %d일')} "
            f"{['오늘', '내일', '모레'][day_offset]}"
            f"</div>",
            unsafe_allow_html=True
        )

        for label, target_time in time_slots:
            data = weather_data.get(
                (date_key, target_time)
            )

            st.markdown(
                f"<div class='weather-card'>",
                unsafe_allow_html=True
            )

            if data:
                temp = data.get("TMP", "-")
                sky = data.get("SKY", "-")
                pty = data.get("PTY", "0")
                pop = data.get("POP", "-")
                pcp = data.get("PCP", "-")
                reh = data.get("REH", "-")
                wsd = data.get("WSD", "-")

                icon, status = weather_status(sky, pty)

                st.markdown(
                    f"""
                    <div class="weather-title">
                        {label} · {target_time[:2]}:00
                    </div>
                    <div style="text-align:center;">
                        <div style="font-size:48px;">{icon}</div>
                        <div class="weather-temp">{temp}℃</div>
                        <div style="color:#9586b7;font-size:17px;">
                            {status}
                        </div>
                    </div>
                    <div class="weather-info">
                        🌧️ 강수확률 : {pop}%
                        <br>
                        💧 강수량 : {rain_text(pcp)}
                        <br>
                        💦 습도 : {reh}%
                        <br>
                        🍃 풍속 : {wsd} m/s
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"""
                    <div class="weather-title">
                        {label} · {target_time[:2]}:00
                    </div>
                    <div class="weather-info">
                        해당 시간의 예보 자료가 아직 없어요.
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            st.markdown("</div>", unsafe_allow_html=True)

except KeyError:
    st.error(
        "Streamlit Secrets에서 kma_api 설정을 확인해 주세요."
    )

except Exception as e:
    st.error(f"날씨 정보를 불러오지 못했어요: {e}")

st.markdown("---")

st.markdown(
    "<p style='text-align:center;color:#a49ab5;'>"
    "🌷 기상청 단기예보 API를 이용한 날씨 서비스"
    "</p>",
    unsafe_allow_html=True
)

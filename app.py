"""
WeatherNow - Modern Weather Forecast Web Application (Pure Python + Streamlit)
Developed by Anushka for College Placement Portfolio.
Uses the OpenWeatherMap Geocoding, Current Weather, and 5-Day Forecast APIs.
"""

import os
from datetime import datetime, timedelta, timezone
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from dotenv import load_dotenv

# --- Load Environment Variables ---
load_dotenv()
APPID = os.getenv("APPID")

# --- Page Configuration ---
st.set_page_config(
    page_title="WeatherNow | Anushka's Weather App",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- Soft Pinkish Gradient Background ---
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #ffd6e8 0%, #ffeaf3 45%, #fff7fa 100%);
    }
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"] {
        display: none;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- OpenWeatherMap API Endpoints ---
GEO_URL = "https://api.openweathermap.org/geo/1.0/direct"
CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
REQUEST_TIMEOUT = 10

EXAMPLE_CITIES = ["New Delhi", "Mumbai", "Bangalore", "London", "New York", "Tokyo"]


def get_weather_emoji(weather_id: int) -> str:
    """Map an OpenWeatherMap condition ID to a weather emoji."""
    if 200 <= weather_id < 300:
        return "⛈️"
    if 300 <= weather_id < 400:
        return "🌦️"
    if 500 <= weather_id < 600:
        return "🌧️"
    if 600 <= weather_id < 700:
        return "❄️"
    if 700 <= weather_id < 800:
        return "🌫️"
    if weather_id == 800:
        return "☀️"
    if weather_id == 801:
        return "🌤️"
    if weather_id == 802:
        return "⛅"
    return "☁️"


def convert_temp(temp_c: float | None, unit: str) -> float | None:
    """Convert Celsius temperature to Fahrenheit if unit == '°F'."""
    if temp_c is None:
        return None
    if unit == "°F":
        return round((temp_c * 9 / 5) + 32, 1)
    return round(temp_c, 1)


@st.cache_data(ttl=1800)
def search_city_coordinates(city_name: str) -> list[dict]:
    """Geocode a city name into matching locations using OpenWeatherMap."""
    response = requests.get(
        GEO_URL,
        params={"q": city_name, "limit": 5, "appid": APPID},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=1800)
def fetch_current_weather(lat: float, lon: float) -> dict:
    """Fetch current weather data from OpenWeatherMap."""
    response = requests.get(
        CURRENT_WEATHER_URL,
        params={"lat": lat, "lon": lon, "units": "metric", "appid": APPID},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=1800)
def fetch_weather_forecast(lat: float, lon: float) -> dict:
    """Fetch 5-day / 3-hour forecast data from OpenWeatherMap."""
    response = requests.get(
        FORECAST_URL,
        params={"lat": lat, "lon": lon, "units": "metric", "appid": APPID},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def add_to_history(location: dict) -> None:
    """Save a searched location to session search history (up to 6 recent items)."""
    history = st.session_state.setdefault("search_history", [])
    label = f"{location['name']}, {location.get('country', '')}".strip(", ")
    history = [item for item in history if item["label"] != label]
    history.insert(0, {"label": label, "location": location})
    st.session_state["search_history"] = history[:6]


def select_city_by_name(city_name: str) -> None:
    """Search a city by name and set it as the active location."""
    with st.spinner(f"Searching for '{city_name}'..."):
        try:
            matches = search_city_coordinates(city_name)
            if not matches:
                st.error(f"City '{city_name}' not found. Please check the spelling and try again.")
                st.session_state["search_results"] = []
            else:
                st.session_state["search_results"] = matches
                st.session_state["selected_location"] = matches[0]
                add_to_history(matches[0])
        except requests.Timeout:
            st.error("The OpenWeatherMap service timed out. Please try again.")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 401:
                st.error("Invalid OpenWeatherMap API key. Please check `APPID` in your `.env` file.")
            else:
                st.error("Unable to reach the OpenWeatherMap Geocoding service right now.")
        except requests.RequestException:
            st.error("Network error while connecting to OpenWeatherMap.")


def build_hourly_dataframe(forecast_data: dict, tz: timezone, unit: str) -> pd.DataFrame:
    """Build a next-24-hours (3-hour step) DataFrame from OpenWeatherMap forecast."""
    entries = forecast_data.get("list", [])[:8]  # Next 24 hours (8 x 3h)
    rows = []
    for idx, entry in enumerate(entries):
        dt_obj = datetime.fromtimestamp(entry["dt"], tz)
        w_info = entry.get("weather", [{}])[0]
        w_id = int(w_info.get("id", 800))
        cond = w_info.get("description", "Clear").capitalize()
        rain_prob = round(entry.get("pop", 0) * 100)
        rows.append({
            "Time": "Next" if idx == 0 else dt_obj.strftime("%I:%M %p").lstrip("0"),
            "Datetime": dt_obj.replace(tzinfo=None),
            "Temperature": convert_temp(entry.get("main", {}).get("temp"), unit),
            "Icon": get_weather_emoji(w_id),
            "Condition": cond,
            "Rain Probability (%)": rain_prob,
        })
    return pd.DataFrame(rows)


def build_daily_dataframe(forecast_data: dict, tz: timezone, unit: str) -> pd.DataFrame:
    """Aggregate 3-hour forecast slots into a 5-day daily outlook DataFrame."""
    entries = forecast_data.get("list", [])
    grouped: dict[datetime.date, list[dict]] = {}
    for entry in entries:
        dt_obj = datetime.fromtimestamp(entry["dt"], tz)
        grouped.setdefault(dt_obj.date(), []).append(entry)

    today = datetime.now(tz).date()
    rows = []
    for day_date, day_entries in list(grouped.items())[:5]:
        temps_min = [e["main"]["temp_min"] for e in day_entries if "main" in e]
        temps_max = [e["main"]["temp_max"] for e in day_entries if "main" in e]
        mid_entry = day_entries[len(day_entries) // 2]
        w_info = mid_entry.get("weather", [{}])[0]
        w_id = int(w_info.get("id", 800))
        cond = w_info.get("description", "Clear").capitalize()

        if day_date == today:
            day_label = "Today"
        elif day_date == today + timedelta(days=1):
            day_label = "Tomorrow"
        else:
            day_label = day_date.strftime("%A")

        rows.append({
            "Day": day_label,
            "Date": day_date.strftime("%d %b %Y"),
            "Icon": get_weather_emoji(w_id),
            "Condition": cond,
            "Max Temp": convert_temp(max(temps_max), unit) if temps_max else None,
            "Min Temp": convert_temp(min(temps_min), unit) if temps_min else None,
        })
    return pd.DataFrame(rows)


# --- API Key Guard ---
if not APPID:
    st.title("🌤️ WeatherNow")
    st.error("OpenWeatherMap API key not found. Please add `APPID=your_api_key` to your `.env` file or environment variables.")
    st.stop()


# --- Session State Initialization ---
if "selected_location" not in st.session_state:
    st.session_state["selected_location"] = None
if "search_results" not in st.session_state:
    st.session_state["search_results"] = []
if "search_history" not in st.session_state:
    st.session_state["search_history"] = []


# --- Header / Home Banner ---
header_left, header_mid, header_right = st.columns([3, 1.2, 1])
with header_left:
    st.title("🌤️ WeatherNow")
    st.subheader("Check the Weather Anywhere, Anytime")
with header_mid:
    now_local = datetime.now()
    st.metric(
        label="Current Date & Time",
        value=now_local.strftime("%I:%M %p").lstrip("0"),
        delta=now_local.strftime("%A, %d %b %Y"),
        delta_color="off",
    )
with header_right:
    temp_unit = st.radio(
        "Unit",
        options=["°C", "°F"],
        horizontal=True,
    )


# --- Search Bar & Example Cities ---
with st.container(border=True):
    with st.form("city_search_form", clear_on_submit=False):
        col_input, col_search, col_refresh = st.columns([4, 1, 1])
        with col_input:
            city_query = st.text_input(
                "Search City",
                placeholder="Enter a city name (e.g., Mumbai, New Delhi, London, Tokyo)...",
                label_visibility="collapsed",
            )
        with col_search:
            search_submitted = st.form_submit_button("🔍 Search", type="primary", use_container_width=True)
        with col_refresh:
            refresh_submitted = st.form_submit_button(
                "🔄 Refresh",
                disabled=st.session_state["selected_location"] is None,
                use_container_width=True,
            )

    # Example cities always available for one-click selection
    st.caption("**Example Cities (Click to Select):**")
    ex_cols = st.columns(len(EXAMPLE_CITIES))
    for col, ex_city in zip(ex_cols, EXAMPLE_CITIES):
        if col.button(f"🌍 {ex_city}", key=f"ex_{ex_city}", use_container_width=True):
            select_city_by_name(ex_city)

    # Recent search history pills
    if st.session_state["search_history"]:
        hist_header, hist_clear = st.columns([5, 1])
        hist_header.caption("**Recent Searches:**")
        if hist_clear.button("Clear", key="clear_hist_btn", use_container_width=True):
            st.session_state["search_history"] = []
            st.rerun()

        hist_cols = st.columns(len(st.session_state["search_history"]))
        for idx, item in enumerate(st.session_state["search_history"]):
            if hist_cols[idx].button(item["label"], key=f"hist_{idx}", use_container_width=True):
                st.session_state["selected_location"] = item["location"]
                st.session_state["search_results"] = []
                st.rerun()


# Handle Form Actions
if search_submitted:
    cleaned_query = city_query.strip()
    if not cleaned_query:
        st.error("Please enter a valid city name before searching.")
    else:
        select_city_by_name(cleaned_query)

if refresh_submitted and st.session_state["selected_location"]:
    st.cache_data.clear()
    st.rerun()

# Allow picking among multiple matching cities if returned
if len(st.session_state["search_results"]) > 1:
    options = st.session_state["search_results"]
    labels = [
        f"{loc.get('name', '')}, {loc.get('state', '')}, {loc.get('country', '')}".replace(", ,", ",")
        for loc in options
    ]
    chosen_label = st.selectbox("Multiple matching locations found — select one:", labels)
    chosen_loc = options[labels.index(chosen_label)]
    if chosen_loc != st.session_state["selected_location"]:
        st.session_state["selected_location"] = chosen_loc
        add_to_history(chosen_loc)


# --- Main Weather Dashboard ---
active_loc = st.session_state["selected_location"]

if not active_loc:
    with st.container(border=True):
        st.info("👋 Welcome, **Anushka**! Type a city name above or click any of the **Example Cities** to view live weather, hourly forecasts, and a 5-day outlook.")
else:
    with st.spinner("Fetching live weather data from OpenWeatherMap..."):
        try:
            current_data = fetch_current_weather(active_loc["lat"], active_loc["lon"])
            forecast_data = fetch_weather_forecast(active_loc["lat"], active_loc["lon"])
        except requests.Timeout:
            st.error("OpenWeatherMap API timed out. Please click Refresh.")
            st.stop()
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 401:
                st.error("Invalid OpenWeatherMap API key. Please check `APPID` in your `.env` file.")
            else:
                st.error("Unable to fetch weather data from OpenWeatherMap right now.")
            st.stop()
        except requests.RequestException:
            st.error("Network error while fetching weather data.")
            st.stop()

    main_info = current_data.get("main", {})
    weather_info = current_data.get("weather", [{}])[0]
    wind_info = current_data.get("wind", {})
    sys_info = current_data.get("sys", {})
    tz_offset = int(current_data.get("timezone", 0))
    local_tz = timezone(timedelta(seconds=tz_offset))

    cur_icon = get_weather_emoji(int(weather_info.get("id", 800)))
    cur_condition = weather_info.get("description", "Clear").capitalize()

    vis_m = current_data.get("visibility")
    vis_km = round(vis_m / 1000, 1) if vis_m is not None else None

    sunrise_ts = sys_info.get("sunrise")
    sunset_ts = sys_info.get("sunset")
    sunrise_str = datetime.fromtimestamp(sunrise_ts, local_tz).strftime("%I:%M %p").lstrip("0") if sunrise_ts else "--"
    sunset_str = datetime.fromtimestamp(sunset_ts, local_tz).strftime("%I:%M %p").lstrip("0") if sunset_ts else "--"

    # Location Header
    city_title = active_loc.get("name", current_data.get("name", "Unknown"))
    region_parts = [p for p in [active_loc.get("state", ""), active_loc.get("country", sys_info.get("country", ""))] if p]
    location_sub = ", ".join(region_parts)

    st.divider()
    st.markdown(f"## {cur_icon} {city_title}")
    if location_sub:
        st.caption(f"{location_sub} • UTC{tz_offset // 3600:+d}:{(abs(tz_offset) % 3600) // 60:02d}")

    # --- Current Weather Section ---
    cur_temp = convert_temp(main_info.get("temp"), temp_unit)
    feels_like = convert_temp(main_info.get("feels_like"), temp_unit)
    min_today = convert_temp(main_info.get("temp_min"), temp_unit)
    max_today = convert_temp(main_info.get("temp_max"), temp_unit)
    wind_kmh = round(wind_info.get("speed", 0) * 3.6, 1)

    with st.container(border=True):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Current Temperature", f"{cur_temp} {temp_unit}", cur_condition)
        m2.metric("Feels Like", f"{feels_like} {temp_unit}")
        m3.metric("Min / Max Temp", f"{min_today}{temp_unit} / {max_today}{temp_unit}")
        m4.metric("Humidity", f"{main_info.get('humidity', '--')} %")

        m5, m6, m7, m8 = st.columns(4)
        m5.metric("Wind Speed", f"{wind_kmh} km/h")
        m6.metric("Atmospheric Pressure", f"{main_info.get('pressure', '--')} hPa")
        m7.metric("Visibility", f"{vis_km} km" if vis_km is not None else "N/A")
        m8.metric("UV Index", "N/A (Free API)")

        s1, s2 = st.columns(2)
        s1.metric("🌅 Sunrise", sunrise_str)
        s2.metric("🌇 Sunset", sunset_str)

    # --- Hourly & 5-Day Forecast Tabs ---
    tab_hourly, tab_weekly = st.tabs(["⏱️ Next 24 Hours (3-Hour Steps)", "📅 5-Day Forecast"])

    with tab_hourly:
        df_hourly = build_hourly_dataframe(forecast_data, local_tz, temp_unit)
        if df_hourly.empty:
            st.info("Hourly forecast data is currently unavailable.")
        else:
            fig_hourly = px.area(
                df_hourly,
                x="Datetime",
                y="Temperature",
                markers=True,
                title=f"Next 24 Hours Temperature Trend ({temp_unit})",
                labels={"Datetime": "Time", "Temperature": f"Temperature ({temp_unit})"},
                color_discrete_sequence=["#0284c7"],
            )
            fig_hourly.update_layout(
                hovermode="x unified",
                margin=dict(l=10, r=10, t=45, b=10),
                paper_bgcolor="rgba(255,255,255,0.7)",
                plot_bgcolor="rgba(255,255,255,0.5)",
            )
            st.plotly_chart(fig_hourly, use_container_width=True)

            st.subheader("Hourly Breakdown")
            display_hourly = df_hourly[["Time", "Icon", "Condition", "Temperature", "Rain Probability (%)"]].copy()
            display_hourly["Temperature"] = display_hourly["Temperature"].apply(lambda v: f"{v} {temp_unit}")
            display_hourly["Rain Probability (%)"] = display_hourly["Rain Probability (%)"].apply(lambda v: f"{v}%")
            st.dataframe(display_hourly, use_container_width=True, hide_index=True)

    with tab_weekly:
        df_daily = build_daily_dataframe(forecast_data, local_tz, temp_unit)
        if df_daily.empty:
            st.info("5-day forecast data is currently unavailable.")
        else:
            fig_daily = px.bar(
                df_daily,
                x="Day",
                y=["Max Temp", "Min Temp"],
                barmode="group",
                title=f"5-Day High & Low Temperature Forecast ({temp_unit})",
                labels={"value": f"Temperature ({temp_unit})", "variable": "Metric"},
                color_discrete_map={"Max Temp": "#0284c7", "Min Temp": "#7dd3fc"},
            )
            fig_daily.update_layout(
                margin=dict(l=10, r=10, t=45, b=10),
                paper_bgcolor="rgba(255,255,255,0.7)",
                plot_bgcolor="rgba(255,255,255,0.5)",
            )
            st.plotly_chart(fig_daily, use_container_width=True)

            st.subheader("5-Day Outlook")
            display_daily = df_daily[["Day", "Date", "Icon", "Condition", "Max Temp", "Min Temp"]].copy()
            display_daily["Max Temp"] = display_daily["Max Temp"].apply(lambda v: f"{v} {temp_unit}")
            display_daily["Min Temp"] = display_daily["Min Temp"].apply(lambda v: f"{v} {temp_unit}")
            st.dataframe(display_daily, use_container_width=True, hide_index=True)

st.divider()
st.caption("WeatherNow • Created by Anushka • Portfolio Project (Python, Streamlit & OpenWeatherMap API)")

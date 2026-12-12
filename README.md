# 🌤️ WeatherNow — Live Weather Forecast Dashboard

**Developed by Anushka** | College Placement Portfolio Project

**WeatherNow** is a modern, responsive, **100% pure-Python** weather forecast web application built with **Streamlit**, **Plotly**, and the **OpenWeatherMap API**.

> *"Check the Weather Anywhere, Anytime"*

---

## ✨ Key Features

- **City Search & Multi-Match Selector**: Search any city worldwide using OpenWeatherMap's Geocoding API.
- **One-Click Example Cities**: Quick-select buttons (`New Delhi`, `Mumbai`, `Bengaluru`, `London`, `New York`, `Tokyo`) right below the search bar.
- **Current Weather Metrics**: Displays temperature, feels-like temperature, min/max temp, humidity, wind speed, atmospheric pressure, visibility, sunrise, and sunset times.
- **Next 24 Hours Forecast**: Interactive Plotly area chart plus 3-hour breakdown with weather icons and rain probability (%).
- **5-Day Weather Forecast**: Grouped high/low temperature chart and 5-day outlook table.
- **°C / °F Unit Conversion**: Instant toggle between Celsius and Fahrenheit.
- **Recent Search History**: Quick-access history pills below the search bar with a Clear button.
- **Refresh & Caching**: 30-minute response caching with a manual **Refresh** button.

---

## 🛠️ Tech Stack

- **Language**: Python 3.10+
- **Web Framework**: Streamlit
- **Data & Visualization**: Pandas, Plotly Express
- **APIs**: OpenWeatherMap Geocoding API, Current Weather API, and 5-Day/3-Hour Forecast API

---

## 🚀 How to Run Locally (Windows PowerShell)

1. **Open PowerShell in the project folder**:
   ```powershell
   cd c:\Users\Rahul\Desktop\anushka\streamlit-weather-app-main
   ```

2. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure your OpenWeatherMap API key**:
   Create a `.env` file in the project root and add:
   ```env
   APPID=your_openweathermap_api_key
   ```

5. **Run the application**:
   ```powershell
   streamlit run app.py
   ```

6. Open the local URL shown in your terminal (usually `http://localhost:8501`).

---

## 📤 How to Upload to GitHub

```powershell
git init
git add .
git commit -m "Add WeatherNow pure-Python Streamlit weather app by Anushka"
git branch -M main
git remote add origin https://github.com/<your-username>/weathernow-python.git
git push -u origin main
```

import streamlit as st
import sqlite3
import requests
import pandas as pd
from datetime import date, datetime

# -------------------------------------------------
# PAGE SETTINGS
# -------------------------------------------------
st.set_page_config(
    page_title="Smart Farmer Weather & Crop Advisory",
    page_icon="🌱",
    layout="wide"
)

DB_NAME = "smart_farm.db"

# -------------------------------------------------
# NATURE THEME
# -------------------------------------------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #f2f8ef 0%, #e8f3e5 100%);
}
[data-testid="stSidebar"] {
    background: #e0efdc;
}
h1, h2, h3 {
    color: #245b36;
}
div.stButton > button {
    background: #347a46;
    color: white;
    border: 0;
    border-radius: 9px;
    padding: 0.55rem 1rem;
}
div.stButton > button:hover {
    background: #245b36;
    color: white;
}
.hero {
    background: linear-gradient(120deg, #245b36, #6eaa65);
    color: white;
    padding: 28px;
    border-radius: 16px;
    margin-bottom: 20px;
}
.small-note {
    color: #55745a;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------
# DATABASE
# -------------------------------------------------
def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS farmers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                district TEXT,
                taluka TEXT,
                village TEXT,
                mobile TEXT NOT NULL,
                land REAL
            )
        """)
        # Add newer columns safely if an older database exists.
        columns = [row[1] for row in conn.execute("PRAGMA table_info(farmers)").fetchall()]
        for column, definition in [
            ("district", "TEXT"),
            ("taluka", "TEXT"),
            ("village", "TEXT"),
            ("land", "REAL")
        ]:
            if column not in columns:
                conn.execute(f"ALTER TABLE farmers ADD COLUMN {column} {definition}")
        conn.commit()

initialize_database()

# -------------------------------------------------
# LANGUAGE
# -------------------------------------------------
language = st.sidebar.selectbox("भाषा / Language", ["मराठी", "English"])
is_mr = language == "मराठी"

labels = {
    "home": "मुख्यपृष्ठ" if is_mr else "Home",
    "registration": "शेतकरी नोंदणी" if is_mr else "Farmer Registration",
    "weather": "हवामान माहिती" if is_mr else "Weather Information",
    "crop": "पीक मार्गदर्शन" if is_mr else "Crop Guidance",
    "records": "शेतकरी नोंदी" if is_mr else "Farmer Records",
    "about": "आमच्याबद्दल" if is_mr else "About Us"
}

page = st.sidebar.radio(
    "विभाग निवडा / Select Section",
    list(labels.values())
)

# -------------------------------------------------
# HOME
# -------------------------------------------------
if page == labels["home"]:
    st.markdown("""
    <div class="hero">
        <h1 style="color:white;">🌱 Smart Management System</h1>
        <h3 style="color:white;">शेतकऱ्यांसाठी हवामान आणि पीक मार्गदर्शन</h3>
        <p>Weather Information • Crop Guidance • Farmer Records</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("🌾 " + ("आपले स्वागत आहे" if is_mr else "Welcome"))
    st.write(
        "या प्रणालीद्वारे शेतकरी नोंदणी, हवामान माहिती, पीक मार्गदर्शन "
        "आणि शेतकरी नोंदी व्यवस्थापित करता येतात."
        if is_mr else
        "Use this system to manage farmer registration, weather information, "
        "crop guidance and farmer records."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("🌦️ " + ("हवामान" if is_mr else "Weather"), "Live")
    with c2:
        st.metric("🌱 " + ("पीक मार्गदर्शन" if is_mr else "Crop Guidance"), "6")
    with c3:
        with get_connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM farmers").fetchone()[0]
        st.metric("👨‍🌾 " + ("नोंदणीकृत शेतकरी" if is_mr else "Registered Farmers"), total)

# -------------------------------------------------
# FARMER REGISTRATION
# -------------------------------------------------
elif page == labels["registration"]:
    st.title("👨‍🌾 " + labels["registration"])
    st.write("शेतकऱ्याची माहिती भरा / Enter farmer details")

    with st.form("farmer_registration_form", clear_on_submit=True):
        name = st.text_input("शेतकऱ्याचे नाव / Farmer Name")
        district = st.text_input("जिल्हा / District")
        taluka = st.text_input("तालुका / Taluka")
        village = st.text_input("गाव / Village")
        mobile = st.text_input("मोबाईल क्रमांक / Mobile Number", max_chars=10)
        land = st.number_input("जमीन (एकर) / Land (Acres)", min_value=0.0, step=0.5)
        submitted = st.form_submit_button("नोंदणी करा / Register")

    if submitted:
        if not name.strip() or not mobile.strip():
            st.error("नाव आणि मोबाईल क्रमांक आवश्यक आहे." if is_mr else "Name and mobile number are required.")
        elif not mobile.isdigit() or len(mobile) != 10:
            st.error("मोबाईल क्रमांक 10 अंकी असावा." if is_mr else "Mobile number must contain 10 digits.")
        elif land <= 0:
            st.error("जमीन 0 पेक्षा जास्त असावी." if is_mr else "Land must be greater than 0.")
        else:
            with get_connection() as conn:
                conn.execute("""
                    INSERT INTO farmers (name, district, taluka, village, mobile, land)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (name.strip(), district.strip(), taluka.strip(), village.strip(), mobile, land))
                conn.commit()
            st.success("शेतकरी नोंदणी यशस्वी झाली!" if is_mr else "Farmer registered successfully!")

# -------------------------------------------------
# WEATHER
# -------------------------------------------------
elif page == labels["weather"]:
    st.title("🌦️ " + labels["weather"])
    city = st.text_input(
        "शहराचे नाव / City name",
        placeholder="Chandvad"
    )

    if st.button("हवामान पाहा / Get Weather"):
        if not city.strip():
            st.warning("शहराचे नाव टाका." if is_mr else "Please enter a city name.")
        else:
            try:
                search_city = "Chandvad" if city.strip().lower() in ["chandvad", "chandwad", "चांदवड"] else city.strip()
                geo_url = "https://geocoding-api.open-meteo.com/v1/search"
                geo_response = requests.get(
                    geo_url,
                    params={"name": search_city, "count": 1, "language": "en", "format": "json"},
                    timeout=20
                )
                geo_response.raise_for_status()
                geo_data = geo_response.json()

                if not geo_data.get("results"):
                    st.error("शहर सापडले नाही. नाव तपासा." if is_mr else "City not found. Check the name.")
                else:
                    place = geo_data["results"][0]
                    lat, lon = place["latitude"], place["longitude"]
                    forecast_url = "https://api.open-meteo.com/v1/forecast"
                    forecast_response = requests.get(
                        forecast_url,
                        params={
                            "latitude": lat,
                            "longitude": lon,
                            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,wind_speed_10m",
                            "hourly": "temperature_2m,apparent_temperature",
                            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                            "forecast_days": 7,
                            "timezone": "auto"
                        },
                        timeout=20
                    )
                    forecast_response.raise_for_status()
                    weather = forecast_response.json()
                    current = weather["current"]

                    st.subheader(f"📍 {place['name']}, {place.get('admin1', '')}")
                    a, b, c, d = st.columns(4)
                    a.metric("🌡️ तापमान" if is_mr else "🌡️ Temperature", f"{current['temperature_2m']} °C")
                    b.metric("🤗 शरीराला लागणारे तापमान" if is_mr else "🤗 Feels Like", f"{current['apparent_temperature']} °C")
                    c.metric("💧 आर्द्रता" if is_mr else "💧 Humidity", f"{current['relative_humidity_2m']} %")
                    d.metric("💨 वाऱ्याचा वेग" if is_mr else "💨 Wind Speed", f"{current['wind_speed_10m']} km/h")

                    # Today's hourly temperature chart (first 24 hours)
                    hourly = weather["hourly"]
                    hourly_df = pd.DataFrame({
                        "Time": hourly["time"][:24],
                        "Temperature": hourly["temperature_2m"][:24],
                        "Feels Like": hourly["apparent_temperature"][:24]
                    })
                    hourly_df["Time"] = pd.to_datetime(hourly_df["Time"]).dt.strftime("%H:%M")
                    hourly_df = hourly_df.set_index("Time")

                    st.subheader("📈 " + ("आजच्या 24 तासांचे तापमान" if is_mr else "Today's 24-Hour Temperature"))
                    st.line_chart(hourly_df)

                    # Seven-day forecast with weekday and date
                    daily = weather["daily"]
                    day_labels = [
                        f"{datetime.strptime(day, '%Y-%m-%d').strftime('%a')} ({datetime.strptime(day, '%Y-%m-%d').strftime('%d-%m')})"
                        for day in daily["time"]
                    ]
                    chart_df = pd.DataFrame({
                        "Day / Date": day_labels,
                        "Maximum": daily["temperature_2m_max"],
                        "Minimum": daily["temperature_2m_min"]
                    }).set_index("Day / Date")

                    st.subheader("📅 " + ("पुढील 7 दिवसांचे तापमान" if is_mr else "Next 7 Days Temperature"))
                    st.line_chart(chart_df)
                    rain_df = pd.DataFrame({
                        "Day / Date": day_labels,
                        "Rain Chance (%)": daily["precipitation_probability_max"]
                    }).set_index("Day / Date")
                    st.subheader("🌧️ " + ("पावसाची शक्यता" if is_mr else "Rain Probability"))
                    st.bar_chart(rain_df)

            except requests.RequestException:
                st.error("हवामान माहिती मिळवता आली नाही. इंटरनेट तपासा." if is_mr else "Could not get weather information. Check your internet connection.")
            except (KeyError, ValueError, TypeError):
                st.error("हवामान माहिती वाचताना त्रुटी आली." if is_mr else "An error occurred while reading weather data.")

# -------------------------------------------------
# CROP GUIDANCE
# -------------------------------------------------
elif page == labels["crop"]:
    st.title("🌱 " + labels["crop"])
    crops = ["कांदा / Onion", "कापूस / Cotton", "सोयाबीन / Soybean",
             "मका / Maize", "द्राक्ष / Grapes", "गहू / Wheat"]
    crop = st.selectbox(
        "🌱 पीक निवडा / Select Crop",
        ["-- पीक निवडा / Select Crop --"] + crops
    )

    crop_info = {
        "कांदा / Onion": {
            "title": "कांदा लागवड मार्गदर्शन / Onion Crop Guidance",
            "योग्य कालावधी": "स्थानिक हवामान आणि वाणानुसार लागवडीचा कालावधी ठरवा.",
            "पाण्याचे नियोजन": "मातीतील ओलावा पाहून गरजेनुसार पाणी द्या; पाणी साचू देऊ नका.",
            "खत व्यवस्थापन": "माती परीक्षणानुसार संतुलित खतांचा वापर करा.",
            "काढणी": "पाती वाळू लागल्यावर आणि कांद्याची मान मऊ झाल्यावर काढणीची तयारी करा."
        },
        "कापूस / Cotton": {
            "title": "कापूस पीक मार्गदर्शन / Cotton Crop Guidance",
            "योग्य कालावधी": "पेरणीपूर्वी स्थानिक कृषी विभागाचा सल्ला घ्या.",
            "पाण्याचे नियोजन": "पिकाच्या अवस्थेनुसार पाणी द्या आणि पाण्याचा निचरा ठेवा.",
            "खत व्यवस्थापन": "माती परीक्षण आणि शिफारशीनुसार खतांचा वापर करा.",
            "काढणी": "बोंडे पूर्ण उमलल्यानंतर स्वच्छ व कोरड्या हवामानात वेचणी करा."
        },
        "सोयाबीन / Soybean": {
            "title": "सोयाबीन पीक मार्गदर्शन / Soybean Crop Guidance",
            "योग्य कालावधी": "पावसाची सुरुवात आणि जमिनीतील ओलावा पाहून पेरणी करा.",
            "पाण्याचे नियोजन": "पाणी साचणार नाही याची काळजी घ्या.",
            "खत व्यवस्थापन": "माती परीक्षणानुसार शिफारस केलेली खते वापरा.",
            "काढणी": "शेंगा परिपक्व झाल्यावर योग्य वेळी काढणी करा."
        },
        "मका / Maize": {
            "title": "मका पीक मार्गदर्शन / Maize Crop Guidance",
            "योग्य कालावधी": "हंगाम व स्थानिक हवामानानुसार पेरणी करा.",
            "पाण्याचे नियोजन": "फुलोरा आणि दाणे भरण्याच्या अवस्थेत पाण्याची कमतरता होऊ देऊ नका.",
            "खत व्यवस्थापन": "माती परीक्षणानुसार खतांचे नियोजन करा.",
            "काढणी": "कणसे परिपक्व व दाणे योग्यरीत्या सुकल्यावर काढणी करा."
        },
        "द्राक्ष / Grapes": {
            "title": "द्राक्ष पीक मार्गदर्शन / Grapes Crop Guidance",
            "योग्य कालावधी": "छाटणी व हंगामाचे नियोजन स्थानिक कृषी तज्ज्ञांच्या सल्ल्याने करा.",
            "पाण्याचे नियोजन": "ठिबक सिंचनाद्वारे गरजेनुसार पाणी द्या.",
            "खत व्यवस्थापन": "माती व पाणी परीक्षणानुसार अन्नद्रव्यांचे नियोजन करा.",
            "काढणी": "बाजारपेठेचा प्रकार आणि फळांची परिपक्वता पाहून काढणी करा."
        },
        "गहू / Wheat": {
            "title": "गहू पीक मार्गदर्शन / Wheat Crop Guidance",
            "योग्य कालावधी": "स्थानिक शिफारशीनुसार योग्य पेरणी कालावधी निवडा.",
            "पाण्याचे नियोजन": "पीक अवस्थेनुसार वेळेवर पाणी द्या.",
            "खत व्यवस्थापन": "माती परीक्षणानुसार संतुलित खतांचा वापर करा.",
            "काढणी": "दाणे कठीण व पीक सोनेरी झाल्यावर काढणी करा."
        }
    }

    if crop != "-- पीक निवडा / Select Crop --":
        selected = crop_info[crop]
        st.subheader("🌾 " + selected["title"])
        for heading, detail in list(selected.items())[1:]:
            st.markdown(f"### 📌 {heading}")
            st.write(detail)
        st.info("महत्त्वाची सूचना: आपल्या भागातील हवामान, माती आणि कृषी विभागाच्या शिफारशींनुसार निर्णय घ्या.")

# -------------------------------------------------
# FARMER RECORDS
# -------------------------------------------------
elif page == labels["records"]:
    st.title("📋 " + labels["records"])
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM farmers ORDER BY id DESC", conn)

    if df.empty:
        st.info("अजून शेतकरी नोंदी उपलब्ध नाहीत." if is_mr else "No farmer records available yet.")
    else:
        search = st.text_input("नाव / गाव / मोबाईल शोधा" if is_mr else "Search name / village / mobile")
        if search.strip():
            mask = df.astype(str).apply(
                lambda col: col.str.contains(search.strip(), case=False, na=False)
            ).any(axis=1)
            df = df[mask]

        st.dataframe(df, use_container_width=True, hide_index=True)

        st.subheader("✏️ " + ("नोंद संपादित करा" if is_mr else "Edit Record"))
        ids = df["id"].tolist()
        if ids:
            selected_id = st.selectbox("नोंद क्रमांक / Record ID", ids)
            selected_row = df[df["id"] == selected_id].iloc[0]

            with st.form("edit_farmer_form"):
                edit_name = st.text_input("नाव / Name", value=str(selected_row["name"] or ""))
                edit_district = st.text_input("जिल्हा / District", value=str(selected_row["district"] or ""))
                edit_taluka = st.text_input("तालुका / Taluka", value=str(selected_row["taluka"] or ""))
                edit_village = st.text_input("गाव / Village", value=str(selected_row["village"] or ""))
                edit_mobile = st.text_input("मोबाईल / Mobile", value=str(selected_row["mobile"] or ""), max_chars=10)
                current_land = float(selected_row["land"]) if pd.notna(selected_row["land"]) else 0.0
                edit_land = st.number_input("जमीन (एकर) / Land (Acres)", min_value=0.0, value=max(0.0, current_land), step=0.5)
                update = st.form_submit_button("Update / अपडेट करा")

            if update:
                if not edit_name.strip() or not edit_mobile.isdigit() or len(edit_mobile) != 10:
                    st.error("नाव आणि योग्य 10 अंकी मोबाईल क्रमांक भरा." if is_mr else "Enter a name and valid 10-digit mobile number.")
                else:
                    with get_connection() as conn:
                        conn.execute("""
                            UPDATE farmers
                            SET name=?, district=?, taluka=?, village=?, mobile=?, land=?
                            WHERE id=?
                        """, (edit_name.strip(), edit_district.strip(), edit_taluka.strip(),
                              edit_village.strip(), edit_mobile, edit_land, int(selected_id)))
                        conn.commit()
                    st.success("नोंद अपडेट झाली. पान Refresh करा." if is_mr else "Record updated. Refresh the page.")
                    st.rerun()

            st.subheader("🗑️ " + ("नोंद हटवा" if is_mr else "Delete Record"))
            confirm_delete = st.checkbox("ही नोंद हटवायची आहे / I want to delete this record")
            if st.button("Delete / हटवा", type="secondary"):
                if confirm_delete:
                    with get_connection() as conn:
                        conn.execute("DELETE FROM farmers WHERE id=?", (int(selected_id),))
                        conn.commit()
                    st.success("नोंद हटवली." if is_mr else "Record deleted.")
                    st.rerun()
                else:
                    st.warning("हटवण्यापूर्वी checkbox निवडा." if is_mr else "Please confirm before deleting.")

# -------------------------------------------------
# ABOUT
# -------------------------------------------------
elif page == labels["about"]:
    st.title("ℹ️ " + labels["about"])
    st.markdown("""
    ### 🌱 Smart Management System
    *Smart Farmer Weather & Crop Advisory*

    *Academic Year / शैक्षणिक वर्ष:* 2026–2027

    *Project Members / प्रकल्प सदस्य:*
    - Kunal Khare
    - Prathamesh Aware
    - Ritesh Dhakne

    *Course:* COPA ITI
    """)
    st.caption("हा शैक्षणिक प्रकल्प माहिती व मार्गदर्शनासाठी तयार केला आहे.")

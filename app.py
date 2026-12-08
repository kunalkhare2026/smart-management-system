import streamlit as st
import sqlite3
import requests
import pandas as pd

st.set_page_config(
    page_title="Smart Farmer Weather & Crop Advisory",
    page_icon="🌱",
    layout="wide"
)

# MAHARASHTRA DISTRICT LIST
@st.cache_data(ttl=86400)
def get_districts():
    url = "http://115.124.105.220/API/GetAllDistricts"

    response = requests.post(url, timeout=20)
    response.raise_for_status()

    return response.json()

DB = "smart_farm.db"

# TALUKA LIST
@st.cache_data(ttl=86400)
def get_talukas(distcode):
    url = (
        "http://115.124.105.220/API/"
        f"GetTalukasOfDistrict?distcode={distcode}"
    )
    response = requests.post(url, timeout=20)
    response.raise_for_status()
    return response.json()


# VILLAGE LIST
@st.cache_data(ttl=86400)
def get_villages(distcode, talukacode):
    url = (
        "http://115.124.105.220/API/"
        f"GetVillagesOfDistrictAndTaluka?"
        f"distcode={distcode}&talukacode={talukacode}"
    )
    response = requests.post(url, timeout=20)
    response.raise_for_status()
    return response.json()


# DATABASE
def setup_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS farmers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                village TEXT NOT NULL,
                mobile TEXT NOT NULL,
                land REAL NOT NULL
            )
        """)

        columns = [
            row[1] for row in
            con.execute("PRAGMA table_info(farmers)").fetchall()
        ]

        if "district" not in columns:
            con.execute(
                "ALTER TABLE farmers ADD COLUMN district TEXT"
            )

        if "taluka" not in columns:
            con.execute(
                "ALTER TABLE farmers ADD COLUMN taluka TEXT"
            )


def save_farmer(name, district, taluka, village, mobile, land):
    with sqlite3.connect(DB) as con:
        con.execute("""
            INSERT INTO farmers
            (name, district, taluka, village, mobile, land)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, district, taluka, village, mobile, land))

def delete_farmer(farmer_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM farmers WHERE id = ?",
        (farmer_id,)
    )

    conn.commit()
    conn.close()


def update_farmer(farmer_id, name, district, taluka, village, mobile, land):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE farmers
        SET name = ?, district = ?, taluka = ?,
            village = ?, mobile = ?, land = ?
        WHERE id = ?
    """, (name, district, taluka, village, mobile, land, farmer_id))

    conn.commit()
    conn.close()


def read_farmers():
    with sqlite3.connect(DB) as con:
        return con.execute("""
            SELECT id, name, district, taluka,
                   village, mobile, land
            FROM farmers
            ORDER BY id DESC
        """).fetchall()


setup_db()

# LOAD MAHARASHTRA DISTRICTS
try:
    districts = get_districts()

    if not isinstance(districts, list):
        raise ValueError("API ने जिल्ह्यांची यादी अपेक्षित स्वरूपात दिलेली नाही.")

    district_options = [
        d["districtnameenglish"] for d in districts
    ]


except Exception as e:
    district_options = []
    district_error = str(e)
    st.error("District API Error:")
    st.code(district_error)

# PROFESSIONAL BLUE DESIGN
st.markdown("""
<style>
.stApp {
    background: #f2f7fc;
}
[data-testid="stSidebar"] {
    background: #12385d;
}
[data-testid="stSidebar"] * {
    color: white;
}
.hero {
    background: linear-gradient(120deg,#12385d,#2876a8);
    padding: 28px;
    border-radius: 16px;
    color: white;
}
.hero h1, .hero p {
    color: white;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 12px;
    border-radius: 12px;
    border: 1px solid #dce8f2;
}
</style>
""", unsafe_allow_html=True)

# LANGUAGE
st.sidebar.markdown("""
### 🌱 Smart Farmer
### Weather & Crop Advisory
""")

lang = st.sidebar.selectbox(
    "Language / भाषा",
    ["मराठी", "English"]
)

mr = lang == "मराठी"

if mr:
    menu = [
        "मुख्यपृष्ठ",
        "शेतकरी नोंदणी",
        "हवामान माहिती",
        "पीक मार्गदर्शन",
        "शेतकरी नोंदी",
        "आमच्याबद्दल"
    ]
else:
    menu = [
        "Home",
        "Farmer Registration",
        "Weather Information",
        "Crop Guidance",
        "Farmer Records",
        "About"
    ]

page = st.sidebar.radio(
    "विभाग निवडा" if mr else "Select Section",
    menu
)

st.sidebar.caption("COPA ITI Project")

# HOME PAGE
if page == menu[0]:

    st.markdown("""
     <div class="hero">
  <h1>🌱 Smart Farmer</h1>
  <h2>Weather & Crop Advisory</h2>
  <p>स्मार्ट शेतकरी हवामान आणि पीक मार्गदर्शन प्रणाली</p>
  </div>
    """, unsafe_allow_html=True)

    st.subheader(
    "Smart Farmer Weather & Crop Advisory मध्ये आपले स्वागत आहे!"
    if mr else "Welcome to Smart Farmer Weather & Crop Advisory!"
    )

    st.write(
        "शेतकरी नोंदणी, हवामान माहिती आणि पीक मार्गदर्शन एकाच ठिकाणी."
        if mr else
        "Farmer registration, weather information and crop guidance in one place."
    )

    farmers = read_farmers()

    a, b, c = st.columns(3)

    a.metric(
        "👨‍🌾 नोंदणीकृत शेतकरी" if mr else "👨‍🌾 Registered Farmers",
        len(farmers)
    )

    b.metric(
        "🌦️ हवामान सेवा" if mr else "🌦️ Weather Service",
        "Live API"
    )

    c.metric(
        "🌱 पीक मार्गदर्शन" if mr else "🌱 Crop Guidance",
        "Available"
    )

    st.subheader("मुख्य सुविधा / Main Features")

    x, y, z = st.columns(3)

    x.info("👨‍🌾 Farmer Registration\n\nशेतकरी नोंदणी")
    y.info("🌦️ Live Weather\n\nहवामान माहिती")
    z.info("🌱 Crop Guidance\n\nपीक मार्गदर्शन")


# FARMER REGISTRATION
elif page == menu[1]:

    st.title("👨‍🌾 " + page)

    if not district_options:
        st.error("जिल्ह्यांची यादी उपलब्ध नाही.")
        st.stop()

    # District
    district = st.selectbox(
        "जिल्हा निवडा / Select District",
        district_options
    )

    try:
        selected_district = next(
            d for d in districts
            if d["districtnameenglish"] == district
        )

        distcode = selected_district["districtcode"]

        # Taluka
        talukas = get_talukas(distcode)

        taluka_options = [
            t["subdistrictnameenglish"] for t in talukas
        ]

        if not taluka_options:
            st.warning("तालुक्यांची यादी उपलब्ध नाही.")
            st.stop()

        taluka = st.selectbox(
            "तालुका निवडा / Select Taluka",
            taluka_options
        )

        selected_taluka = next(
            t for t in talukas
            if t["subdistrictnameenglish"] == taluka
        )

        talukacode = selected_taluka["subdistrictcode"]

        # Village
        villages = get_villages(distcode, talukacode)

        village_options = [
            v["villagenameenglish"] for v in villages
        ]

        if not village_options:
            st.warning("गावांची यादी उपलब्ध नाही.")
            st.stop()

        village = st.selectbox(
            "गाव निवडा / Select Village",
            village_options
        )

    except Exception as e:
        st.error(f"यादी लोड करताना समस्या: {e}")
        st.stop()

    # Farmer Details
    name = st.text_input("शेतकऱ्याचे नाव / Farmer Name")

    mobile = st.text_input(
        "मोबाईल नंबर / Mobile Number",
        max_chars=10
    )

    land = st.number_input(
        "शेतीचे क्षेत्र (एकर) / Land (acres)",
        min_value=0.0,
        step=0.5
    )

    if st.button("माहिती नोंदवा / Save Details"):

        if not name.strip():
            st.warning("शेतकऱ्याचे नाव भरा.")

        elif not mobile.isdigit() or len(mobile) != 10:
            st.warning("योग्य 10 अंकी मोबाईल नंबर भरा.")

        elif land <= 0:
            st.warning("शेतीचे क्षेत्र भरा.")

        else:
            save_farmer(
                name,
                district,
                taluka,
                village,
                mobile,
                land
            )

            st.success("माहिती यशस्वीरित्या सेव्ह झाली!")

# WEATHER INFORMATION
elif page == menu[2]:

    st.title("🌦️ " + page)

    city = st.text_input(
        "शहराचे नाव / City name",
        placeholder="Chandvad"
    )

    if st.button("हवामान पाहा / Get Weather", type="primary"):

        if not city.strip():
            st.warning("शहराचे नाव टाका.")

        else:
            try:
                # Chandvad direct location
                if city.strip().lower() in [
                    "chandvad", "chandwad", "chandvad", "चांदवड"
                ]:
                    loc = {
                        "name": "Chandvad",
                        "country": "India",
                        "latitude": 20.33,
                        "longitude": 74.24
                    }

                else:
                    g = requests.get(
                        "https://geocoding-api.open-meteo.com/v1/search",
                        params={
                            "name": city.strip(),
                            "count": 10,
                            "language": "en"
                        },
                        timeout=15
                    )

                    g.raise_for_status()
                    results = g.json().get("results", [])

                    if not results:
                        st.error("शहर सापडले नाही.")
                        st.stop()

                    loc = results[0]

                # Get Weather
                r = requests.get(
                    "https://api.open-meteo.com/v1/forecast",
                    params={
                        "latitude": loc["latitude"],
                        "longitude": loc["longitude"],
                        "current": (
                            "temperature_2m,"
                            "relative_humidity_2m,"
                            "apparent_temperature,"
                            "precipitation,"
                            "wind_speed_10m,"
                            "weather_code"
                        )
                    },
                    timeout=15
                )

                r.raise_for_status()
                cur = r.json()["current"]

                st.success(
                    f"{loc['name']}, {loc['country']}"
                )

                a, b, c = st.columns(3)

                a.metric("Temperature", f"{cur['temperature_2m']} °C")
                b.metric("Humidity", f"{cur['relative_humidity_2m']} %")
                c.metric("Wind Speed", f"{cur['wind_speed_10m']} km/h")

                a.metric("Feels Like", f"{cur['apparent_temperature']} °C")
                b.metric("Precipitation", f"{cur['precipitation']} mm")

                st.write("Weather Code:", cur["weather_code"])

            except requests.RequestException as e:
                st.error(f"Weather Error: {e}")


# CROP GUIDANCE
elif page == menu[3]:

    st.title("🌱 " + page)

    crops = {
        "कापूस / Cotton": (
            "मातीतील ओलावा पाहून पाणी द्या.",
            "तण व किडींचे निरीक्षण करा."
        ),

        "सोयाबीन / Soybean": (
            "पाणी साचू देऊ नका.",
            "पिकाचे नियमित निरीक्षण करा."
        ),

        "कांदा / Onion": (
            "गरजेनुसार नियंत्रित पाणी द्या.",
            "तण नियंत्रण व साठवणीकडे लक्ष द्या."
        ),

        "मका / Maize": (
            "वाढीच्या अवस्थेनुसार पाणी द्या.",
            "तण व पानांचे निरीक्षण करा."
        ),

        "द्राक्ष / Grapes": (
            "माती व हवामानानुसार पाणी द्या.",
            "वेलींना आधार द्या व रोग तपासा."
        ),

        "गहू / Wheat": (
            "वाढीच्या अवस्थेनुसार पाणी द्या.",
            "तण व रोगांचे निरीक्षण करा."
        )
    }

    crop = st.selectbox(
        "पीक निवडा / Select Crop",
        list(crops)
    )

    st.success(
        "निवडलेले पीक / Selected Crop: " + crop
    )

    a, b = st.columns(2)

    a.subheader("💧 पाणी व्यवस्थापन / Water")
    a.write(crops[crop][0])

    b.subheader("🌿 पिकांची काळजी / Crop Care")
    b.write(crops[crop][1])

    st.subheader("🧪 खतांचा सल्ला / Fertilizer Advice")

    st.info(
        "माती परीक्षण करून स्थानिक कृषी शिफारसीनुसार खत वापरा."
    )


# FARMER RECORDS
elif page == menu[4]:

    st.title("📋 " + page)

    data = read_farmers()

    if data:
        df = pd.DataFrame(
            data,
            columns=[
                "ID",
                "Farmer Name",
                "District",
                "Taluka",
                "Village",
                "Mobile Number",
                "Land (Acres)"
            ]
        )

        search = st.text_input(
            "🔍 शेतकरी शोधा / Search Farmer"
        )

        if search:
            df = df[
                df.astype(str).apply(
                    lambda row: row.str.contains(
                        search,
                        case=False,
                        na=False
                    ).any(),
                    axis=1
                )
            ]

        if not df.empty:

            st.dataframe(
                df,
                hide_index=True,
                use_container_width=True
            )

            # EDIT FARMER
            st.subheader("✏️ Edit Farmer Record")

            edit_id = st.selectbox(
                "Select Farmer ID",
                df["ID"].tolist(),
                key="edit_farmer_id"
            )

            farmer = df[df["ID"] == edit_id].iloc[0]

            with st.form("edit_farmer_form"):
                edit_name = st.text_input(
                    "Farmer Name",
                    value=str(farmer["Farmer Name"])
                )
                edit_district = st.text_input(
                    "District",
                    value=str(farmer["District"])
                )
                edit_taluka = st.text_input(
                    "Taluka",
                    value=str(farmer["Taluka"])
                )
                edit_village = st.text_input(
                    "Village",
                    value=str(farmer["Village"])
                )
                edit_mobile = st.text_input(
                    "Mobile Number",
                    value=str(farmer["Mobile Number"])
                )
                edit_land = st.number_input(
                    "Land (Acres)",
                    min_value=0.0,
                    value=float(farmer["Land (Acres)"]),step=0.5
                )

                update = st.form_submit_button("Update Record")

                if update:
                    if (edit_name.strip()
                        and edit_mobile.isdigit()
                        and len(edit_mobile) == 10
                        and edit_land > 0):

                        update_farmer(
                            int(edit_id),
                            edit_name,
                            edit_district,
                            edit_taluka,
                            edit_village,
                            edit_mobile,
                            edit_land
                        )

                        st.success("माहिती अपडेट झाली!")
                        st.rerun()
                    else:
                        st.warning("कृपया योग्य माहिती भरा.")

            # DELETE FARMER
            st.subheader("🗑️ Delete Farmer Record")

            selected_id = st.selectbox(
                "Select Farmer ID to Delete",
                df["ID"].tolist(),
                key="delete_farmer_id"
            )

            confirm = st.checkbox(
                "मी ही नोंद डिलीट करण्यास सहमत आहे."
            )

            if st.button("Delete Record"):
                if confirm:
                    delete_farmer(int(selected_id))
                    st.success("नोंद डिलीट झाली!")
                    st.rerun()
                else:
                    st.warning("कृपया आधी Confirmation द्या.")

        else:
            st.warning("नोंद सापडली नाही. / No record found.")

    else:
        st.info("अजून नोंदी नाहीत. / No records yet.")

# ABOUT
else:

    st.title("ℹ️ " + page)

    st.markdown("## 🌱 Smart Farmer Weather & Crop Advisory")

    st.subheader(
    "Smart Farmer Weather & Crop Advisory"
)

    st.write(
        "Python, Streamlit आणि SQLite वापरून तयार केलेला "
        "COPA ITI शैक्षणिक प्रकल्प."
    )

    st.info("📅 Academic Year / शैक्षणिक वर्ष: 2026-2027")

    st.subheader("👨‍🎓 Project Team / प्रकल्प विद्यार्थी")

    students = [
        "Kunal Khare",
        "Prathamesh Aware",
        "Ritesh Dhakne",
    ]

    for i, student in enumerate(students, start=1):
        st.write(f"*{i}. {student}*")

    st.markdown("---")

    st.caption(
        "पीक मार्गदर्शन प्राथमिक स्वरूपाचे आहे. "
        "प्रत्यक्ष खत/औषध वापरण्यापूर्वी कृषी तज्ज्ञांचा सल्ला घ्या."
    )

    st.success("Thank You! 🌱")

# FOOTER
st.markdown("---")

st.caption(
    "🌱 Smart Farmer Weather & Crop Advisory"
)

st.success("Smart Management System Updated Successfully!")

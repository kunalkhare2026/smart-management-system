import streamlit as st
import sqlite3
import requests
import pandas as pd
import hmac
import hashlib
import secrets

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
        if "username" not in columns:
            con.execute(
                 "ALTER TABLE farmers ADD COLUMN username TEXT"
            )

        if "password_hash" not in columns:
             con.execute(
                    "ALTER TABLE farmers ADD COLUMN password_hash TEXT"
            )


def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return salt + "$" + password_hash

def verify_password(password, stored_hash):
    try:
        salt, saved_hash = stored_hash.split("$", 1)

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200000
        ).hex()

        return hmac.compare_digest(new_hash, saved_hash)

    except (ValueError, AttributeError):
        return False

def username_exists(username):
    with sqlite3.connect(DB) as con:
        result = con.execute(
            "SELECT id FROM farmers WHERE username = ?",
            (username,)
        ).fetchone()

    return result is not None


def save_farmer(name, district, taluka, village, mobile, land, username, password):
    password_hash = hash_password(password)

    with sqlite3.connect(DB) as con:
        con.execute("""
            INSERT INTO farmers
            (name, district, taluka, village, mobile, land, username, password_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, district, taluka, village,
            mobile, land, username, password_hash
        ))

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

def get_farmer_by_username(username):
    with sqlite3.connect(DB) as con:
        return con.execute("""
            SELECT id, name, district, taluka,
                   village, mobile, land, password_hash
            FROM farmers
            WHERE username = ?
        """, (username,)).fetchone()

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

# LANGUAGE AND NAVIGATION

if "page_index" not in st.session_state:
    st.session_state.page_index = 0

lang = st.selectbox(
    "Language / भाषा",
    ["मराठी", "English"]
)

mr = lang == "मराठी"

if mr:
    menu = [
        "मुख्यपृष्ठ",
        "शेतकरी नोंदणी",
        "शेतकरी लॉगिन",
        "हवामान माहिती",
        "पीक मार्गदर्शन",
        "शेतकरी नोंदी",
        "आमच्याबद्दल"
    ]
else:
    menu = [
        "Home",
        "Farmer Registration",
        "Farmer Login",
        "Weather Information",
        "Crop Guidance",
        "Farmer Records",
        "About"
    ]

page = menu[st.session_state.page_index]

# HIDE SIDEBAR
st.markdown("""
<style>
[data-testid="stSidebar"] {
    display: none;
}
[data-testid="collapsedControl"] {
    display: none;
}
</style>
""", unsafe_allow_html=True)

# BACK TO HOME BUTTON
if st.session_state.page_index != 0:
    if st.button("🏠 Home / मुख्यपृष्ठ"):
        st.session_state.page_index = 0
        st.rerun()

# HOME PAGE
if page == menu[0]:

    st.markdown("""
    <div class="hero">
        <h1>🌱 Smart Farmer Weather & Crop Advisory</h1>
        <p>स्मार्ट शेतकरी हवामान आणि पीक मार्गदर्शन प्रणाली 🌱</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader(
        "आपले स्वागत आहे!" if mr else "Welcome!"
    )

    st.write(
        "शेतकरी नोंदणी, हवामान माहिती आणि पीक मार्गदर्शन."
        if mr else
        "Farmer registration, weather information and crop guidance."
    )

    farmers = read_farmers()

    a, b, c = st.columns(3)

    a.metric("👨‍🌾 शेतकरी" if mr else "👨‍🌾 Farmers", len(farmers))
    b.metric("🌦️ Weather", "Live API")
    c.metric("🌱 Crop Guidance", "Available")

    st.subheader("मुख्य सुविधा / Main Features")

    features = [
    ("👨‍🌾 Farmer Registration", "शेतकरी नोंदणी", 1),
    ("🔐 Farmer Login", "शेतकरी लॉगिन", 2),
    ("🌦️ Live Weather", "हवामान माहिती", 3),
    ("🌱 Crop Guidance", "पीक मार्गदर्शन", 4),
    ("ℹ️ About Project", "प्रकल्पाबद्दल", 6)
    ]

    for english, marathi, index in features:
        label = marathi if mr else english

        if st.button(
            label,
            key=f"feature_{index}",
            use_container_width=True
        ):
            st.session_state.page_index = index
            st.rerun()


# FARMER REGISTRATION
elif page == menu[1]:

    st.title("👨‍🌾 " + page)

    if not district_options:
        st.error("जिल्ह्यांची यादी उपलब्ध नाही.")
        st.stop()

    try:
        district = st.selectbox(
            "जिल्हा निवडा / Select District",
            district_options,
            key="registration_district"
        )

        selected_district = next(
            d for d in districts
            if d["districtnameenglish"] == district
        )

        distcode = selected_district["districtcode"]

        # TALUKA
        talukas = get_talukas(distcode)

        taluka_options = [
            t["subdistrictnameenglish"] for t in talukas
        ]

        if not taluka_options:
            st.warning("तालुक्यांची यादी उपलब्ध नाही.")
            st.stop()

        taluka = st.selectbox(
            "तालुका निवडा / Select Taluka",
            taluka_options,
            key="registration_taluka"
        )

        selected_taluka = next(
            t for t in talukas
            if t["subdistrictnameenglish"] == taluka
        )

        talukacode = selected_taluka["subdistrictcode"]

        # VILLAGE
        villages = get_villages(distcode, talukacode)

        village_options = [
            v["villagenameenglish"] for v in villages
        ]

        if not village_options:
            st.warning("गावांची यादी उपलब्ध नाही.")
            st.stop()

        village = st.selectbox(
            "गाव निवडा / Select Village",
            village_options,
            key="registration_village"
        )

    except Exception as e:
        st.error(f"यादी लोड करताना समस्या: {e}")
        st.stop()

    name = st.text_input(
        "शेतकऱ्याचे नाव / Farmer Name",
        key="registration_name"
    )

    mobile = st.text_input(
        "मोबाईल नंबर / Mobile Number",
        max_chars=10,
        key="registration_mobile"
    )

    land = st.number_input(
        "शेतीचे क्षेत्र (एकर) / Land (Acres)",
        min_value=0.0,
        step=0.5,
        key="registration_land"
    )

    username = st.text_input(
    "Username तयार करा",
    key="farmer_username"
    )

    password = st.text_input(
    "Password तयार करा",
    type="password",
    key="farmer_password"
    )

    if st.button("माहिती नोंदवा / Save Details"):

        if not name.strip():
            st.warning("शेतकऱ्याचे नाव भरा.")

        elif not mobile.isdigit() or len(mobile) != 10:
            st.warning("योग्य 10 अंकी मोबाईल नंबर भरा.")

        elif land <= 0:
            st.warning("शेतीचे क्षेत्र भरा.")

        elif not username.strip() or " " in username:
            st.warning("योग्य Username तयार करा. Space वापरू नका.")

        elif len(password) < 8:
            st.warning("Password किमान 8 अक्षरांचा असावा.")

        elif username_exists(username.strip()):
            st.warning("हा Username आधीच वापरला आहे.")

        else:
            save_farmer(
                name,
                district,
                taluka,
                village,
                mobile,
                land,
                username.strip(),
                password
            )

            st.success("शेतकरी नोंदणी यशस्वी झाली!")

# FARMER LOGIN
elif page == menu[2]:

    st.title("🔐 शेतकरी लॉगिन / Farmer Login")

    if "farmer_logged_in" not in st.session_state:
        st.session_state.farmer_logged_in = False

    if not st.session_state.farmer_logged_in:

        with st.form("farmer_login_form"):

            username = st.text_input("Username")

            password = st.text_input(
                "Password",
                type="password"
            )

            login = st.form_submit_button("Login / लॉगिन")

            if login:

                farmer = get_farmer_by_username(
                    username.strip()
                )

                if farmer and verify_password(
                    password,
                    farmer[7]
                ):

                    st.session_state.farmer_logged_in = True
                    st.session_state.farmer_id = farmer[0]

                    st.success("लॉगिन यशस्वी!")
                    st.rerun()

                else:
                    st.error("चुकीचे Username किंवा Password!")

    else:

        st.subheader("👨‍🌾 माझी माहिती / My Profile")

        with sqlite3.connect(DB) as con:
            farmer = con.execute("""
                SELECT id, name, district, taluka,
                       village, mobile, land
                FROM farmers
                WHERE id = ?
            """, (
                st.session_state.farmer_id,
            )).fetchone()

        if farmer:

            st.write("*नाव / Name:*", farmer[1])
            st.write("*जिल्हा / District:*", farmer[2])
            st.write("*तालुका / Taluka:*", farmer[3])
            st.write("*गाव / Village:*", farmer[4])
            st.write("*मोबाईल / Mobile:*", farmer[5])
            st.write("*शेती / Land:*", farmer[6], "एकर")

        else:
            st.warning("माहिती उपलब्ध नाही.")

        if st.button("🔒 Logout / बाहेर पडा"):
            st.session_state.farmer_logged_in = False
            st.session_state.pop("farmer_id", None)
            st.rerun()

# WEATHER INFORMATION
elif page == menu[3]:

    st.title("🌿 हवामान माहिती")
    st.caption("आजचे हवामान आणि पुढील 7 दिवसांचा अंदाज")

    city = st.text_input(
        "शहराचे नाव टाका",
        placeholder="चांदवड",
        key="weather_city"
    )

    if st.button("🌤️ हवामान पाहा", use_container_width=True):

        if not city.strip():
            st.warning("कृपया शहराचे नाव टाका.")

        else:
            try:
                # LOCATION
                if city.strip().lower() in [
                    "chandvad", "chandwad", "चांदवड"
                ]:
                    loc = {
                        "name": "चांदवड",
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

                # WEATHER API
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
                        ),

                        "hourly": "temperature_2m",

                        "daily": (
                            "temperature_2m_max,"
                            "temperature_2m_min,"
                            "precipitation_probability_max"
                        ),

                        "forecast_days": 7,
                        "timezone": "auto"
                    },
                    timeout=20
                )

                r.raise_for_status()
                data = r.json()

                cur = data["current"]
                hourly = data["hourly"]
                daily = data["daily"]

                st.success(
                    f"📍 {loc['name']}, {loc['country']}"
                )

                # TODAY WEATHER
                st.subheader("🌤️ आजचे हवामान")

                left, right = st.columns([2, 1])

                with left:

                    st.markdown("### 📈 आजचा तापमान आलेख")

                    today = cur["time"][:10]

                    hours = [
                        i for i, t in enumerate(hourly["time"])
                        if t.startswith(today)
                    ]

                    chart_data = pd.DataFrame({
                        "वेळ": [
                            hourly["time"][i][11:16]
                            for i in hours
                        ],
                        "तापमान (°C)": [
                            hourly["temperature_2m"][i]
                            for i in hours
                        ]
                    })

                    st.line_chart(
                        chart_data.set_index("वेळ"),
                        use_container_width=True
                    )

                with right:

                    st.markdown("### 🌡️ सध्याची माहिती")

                    st.metric(
                        "तापमान",
                        f"{cur['temperature_2m']} °C"
                    )

                    st.metric(
                        "आर्द्रता",
                        f"{cur['relative_humidity_2m']} %"
                    )

                    st.metric(
                        "वाऱ्याचा वेग",
                        f"{cur['wind_speed_10m']} km/h"
                    )

                    st.metric(
                        "शरीराला जाणवणारे तापमान",
                        f"{cur['apparent_temperature']} °C"
                    )

                    st.metric(
                        "पर्जन्यमान",
                        f"{cur['precipitation']} mm"
                    )

                # NEXT 7 DAYS
                st.divider()

                st.subheader("📅 पुढील 7 दिवसांचा हवामान अंदाज")

                marathi_days = [
                    "सोमवार", "मंगळवार", "बुधवार",
                    "गुरुवार", "शुक्रवार", "शनिवार",
                    "रविवार"
                ]

                forecast_rows = []

                for i in range(len(daily["time"])):

                    date = pd.to_datetime(daily["time"][i])

                    day_name = marathi_days[date.weekday()]

                    forecast_rows.append({
                        "वार": day_name,
                        "तारीख": date.strftime("%d-%m-%Y"),
                        "कमाल तापमान (°C)": daily["temperature_2m_max"][i],
                        "किमान तापमान (°C)": daily["temperature_2m_min"][i],
                        "पावसाची शक्यता (%)": daily["precipitation_probability_max"][i]
                    })

                forecast_df = pd.DataFrame(forecast_rows)
              # COMPACT CENTER ALIGNED TABLE

                styled_df = (
                    forecast_df.style
                    .set_properties(
                        **{
                            "text-align": "center",
                            "padding": "5px",
                            "width": "110px",
                            "max-width": "110px"
                        }
                    )
                    .set_properties(
                        subset=["वार", "तारीख"],
                        **{
                            "width": "80px",
                            "max-width": "80px"
                        }
                    )
                    .set_table_styles([
                        {
                            "selector": "th",
                            "props": [
                                ("text-align", "center"),
                                ("padding", "6px"),
                                ("white-space", "normal")
                            ]
                        },
                        {
                            "selector": "table",
                            "props": [
                                ("table-layout", "fixed"),
                                ("width", "auto"),
                                ("margin", "auto")
                            ]
                        }
                    ])
                )

                st.table(styled_df)
                
                    

            except requests.RequestException as e:
                st.error(f"हवामान माहिती मिळवताना त्रुटी: {e}")

            except Exception as e:
                st.error(f"काहीतरी चूक झाली: {e}")


# CROP GUIDANCE
elif page == menu[4]:

    st.title("🌱 Smart Crop Advisory")
    st.caption("स्मार्ट पीक मार्गदर्शन | Smart Farming Information")

    st.subheader("📷 Crop Camera & Image Upload")
    st.caption("स्मार्ट पीक मार्गदर्शन | Smart Farming Information")

    camera_photo = st.camera_input(
        "📸 पिकाचा फोटो काढा",
        key="crop_camera"
    )

    st.markdown("### 🖼️ Gallery मधून फोटो निवडा")

    uploaded_photo = st.file_uploader(
        "Select Crop Image",
        type=["jpg", "jpeg", "png"],
        key="crop_gallery",
        label_visibility="visible"
    )

    if uploaded_photo:
        st.success("Photo Uploaded Successfully!")
        st.image(uploaded_photo, use_container_width=True)

    crop_data = {

        "कापूस / Cotton": {
            "🌤️ हवामान सल्ला": "उबदार हवामान आणि पिकाच्या सुरुवातीच्या वाढीसाठी योग्य परिस्थिती आवश्यक असते. अतिवृष्टी आणि पाणी साचण्यापासून संरक्षण करा.",
            "🌾 जमिनीचा प्रकार": "मध्यम ते खोल, पाण्याचा निचरा होणारी काळी जमीन उपयुक्त असते.",
            "🐛 कीड व रोग": "बोंडअळी, मावा, तुडतुडे आणि पानांवरील रोगांची नियमित पाहणी करा. प्रादुर्भाव दिसल्यास कृषी तज्ज्ञांचा सल्ला घ्या.",
            "💧 सिंचन पद्धती": "ठिबक सिंचन किंवा योग्य पद्धतीने पाणी द्या. जमिनीत पाणी साचू देऊ नका.",
            "📅 वाढीचे टप्पे": "उगवण, रोपवाढ, फुलधारणा, बोंडधारणा आणि बोंड उघडणे.",
            "🌿 आंतरपीक": "हिरवा मूग, उडीद किंवा सोयाबीन यांसारख्या पिकांचा विचार करता येतो.",
            "📊 उत्पादन व साठवणूक": "पूर्ण वाढलेला कापूस वेचून स्वच्छ आणि कोरड्या जागी साठवा.",
            "⚠️ महत्त्वाच्या सूचना": "शेतातील तण नियंत्रण, पिकांचे निरीक्षण आणि योग्य वेळी वेचणी करा.",
            "📚 कृषी योजना": "पीक विमा, कृषी यांत्रिकीकरण आणि इतर लागू योजनांची अधिकृत माहिती तपासा."
        },

        "सोयाबीन / Soybean": {
            "🌤️ हवामान सल्ला": "सोयाबीनसाठी उबदार हवामान आणि योग्य पावसाची गरज असते. सतत पाणी साचणे टाळा.",
            "🌾 जमिनीचा प्रकार": "मध्यम ते खोल, चांगला निचरा असलेली जमीन योग्य असते.",
            "🐛 कीड व रोग": "पिवळा मोझॅक, खोडमाशी आणि पाने खाणाऱ्या अळ्यांचे निरीक्षण करा.",
            "💧 सिंचन पद्धती": "पावसाचा अंदाज आणि जमिनीतील ओलावा पाहून सिंचनाचे नियोजन करा.",
            "📅 वाढीचे टप्पे": "उगवण, फांद्या फुटणे, फुलधारणा, शेंगा तयार होणे आणि दाणे भरणे.",
            "🌿 आंतरपीक": "तूर किंवा इतर योग्य पिकांसोबत आंतरपीक पद्धतीचा विचार करता येतो.",
            "📊 उत्पादन व साठवणूक": "शेंगा परिपक्व झाल्यावर काढणी करा. दाणे वाळवून कोरड्या जागी ठेवा.",
            "⚠️ महत्त्वाच्या सूचना": "पाणी साचू देऊ नका. बियाण्याची गुणवत्ता आणि पेरणीची वेळ तपासा.",
            "📚 कृषी योजना": "पीक विमा आणि शासकीय अनुदान योजनांची माहिती तपासा."
        },

        "कांदा / Onion": {
            "🌤️ हवामान सल्ला": "कांद्याच्या वाढीसाठी सौम्य हवामान उपयुक्त असते. अतिउष्णता आणि अवकाळी पावसाची काळजी घ्या.",
            "🌾 जमिनीचा प्रकार": "भुसभुशीत, सुपीक आणि चांगला निचरा होणारी जमीन उपयुक्त असते.",
            "🐛 कीड व रोग": "फुलकिडे, जांभळा करपा आणि मुळकुज यांचे नियमित निरीक्षण करा.",
            "💧 सिंचन पद्धती": "हलक्या प्रमाणात आणि गरजेनुसार पाणी द्या. पाणी साचू देऊ नका.",
            "📅 वाढीचे टप्पे": "रोपवाटिका, पुनर्लागवड, पानांची वाढ, कांदा तयार होणे आणि परिपक्वता.",
            "🌿 आंतरपीक": "कांद्याच्या हंगामानुसार आणि लागवडीच्या पद्धतीनुसार योग्य आंतरपीक निवडा.",
            "📊 उत्पादन व साठवणूक": "योग्य परिपक्वतेनंतर कांद्याची काढणी करून व्यवस्थित वाळवा. हवेशीर जागेत साठवा.",
            "⚠️ महत्त्वाच्या सूचना": "रोपांची गुणवत्ता, योग्य अंतर आणि शेतातील निचरा याकडे लक्ष द्या.",
            "📚 कृषी योजना": "पीक विमा, कांदा साठवणूक आणि कृषी अनुदान योजनांची अधिकृत माहिती तपासा."
        },

        "मका / Maize": {
            "🌤️ हवामान सल्ला": "मक्यासाठी उबदार हवामान योग्य असते. फुलोरा आणि दाणे भरण्याच्या काळात पाण्याचा ताण टाळा.",
            "🌾 जमिनीचा प्रकार": "सुपीक, मध्यम आणि चांगला निचरा असलेली जमीन उपयुक्त असते.",
            "🐛 कीड व रोग": "लष्करी अळी, खोडकिडा आणि पानांवरील रोगांची पाहणी करा.",
            "💧 सिंचन पद्धती": "पिकाच्या वाढीच्या टप्प्यानुसार पाणी द्या. विशेषतः फुलोरा आणि दाणे भरण्याच्या काळात लक्ष द्या.",
            "📅 वाढीचे टप्पे": "उगवण, पानांची वाढ, तुरा येणे, कणसात दाणे तयार होणे आणि परिपक्वता.",
            "🌿 आंतरपीक": "योग्य अंतर आणि हंगामानुसार कडधान्य पिकांचा विचार करता येतो.",
            "📊 उत्पादन व साठवणूक": "कणसे परिपक्व झाल्यावर काढणी करा. दाणे योग्य प्रकारे वाळवून साठवा.",
            "⚠️ महत्त्वाच्या सूचना": "तण नियंत्रण, योग्य अंतर आणि पिकांचे नियमित निरीक्षण करा.",
            "📚 कृषी योजना": "पीक विमा आणि कृषी यांत्रिकीकरण योजनांची माहिती तपासा."
        },

        "द्राक्ष / Grapes": {
            "🌤️ हवामान सल्ला": "द्राक्षांसाठी योग्य तापमान आणि हवामान व्यवस्थापन महत्त्वाचे आहे. पावसाळ्यात रोगांचा धोका वाढू शकतो.",
            "🌾 जमिनीचा प्रकार": "खोल, सुपीक आणि चांगला निचरा असलेली जमीन आवश्यक असते.",
            "🐛 कीड व रोग": "भुरी, केवडा आणि मिलीबग यांचे नियमित निरीक्षण करा.",
            "💧 सिंचन पद्धती": "ठिबक सिंचनाद्वारे पिकाच्या वाढीच्या टप्प्यानुसार पाणी व्यवस्थापन करा.",
            "📅 वाढीचे टप्पे": "छाटणी, नवीन फुटी, फुलोरा, फळधारणा, घड वाढ आणि फळ परिपक्वता.",
            "🌿 आंतरपीक": "द्राक्षबागेत आंतरपीक घेण्यापूर्वी तज्ज्ञांचा सल्ला घ्या.",
            "📊 उत्पादन व साठवणूक": "योग्य परिपक्वतेवर घडांची काढणी करा. वाहतूक आणि साठवणुकीत काळजी घ्या.",
            "⚠️ महत्त्वाच्या सूचना": "छाटणी, वेलींचे व्यवस्थापन, घडांची गुणवत्ता आणि रोगांचे निरीक्षण करा.",
            "📚 कृषी योजना": "फलोत्पादन, ठिबक सिंचन आणि शासकीय अनुदान योजनांची माहिती तपासा."
        },

        "गहू / Wheat": {
            "🌤️ हवामान सल्ला": "गव्हासाठी थंड हवामान उपयुक्त असते. दाणे भरण्याच्या वेळी जास्त उष्णतेचा परिणाम होऊ शकतो.",
            "🌾 जमिनीचा प्रकार": "सुपीक, मध्यम ते भारी आणि पाण्याचा योग्य निचरा होणारी जमीन उपयुक्त असते.",
            "🐛 कीड व रोग": "तांबेरा, तुडतुडे आणि इतर पानांवरील रोगांचे निरीक्षण करा.",
            "💧 सिंचन पद्धती": "पिकाच्या महत्त्वाच्या वाढीच्या टप्प्यांनुसार सिंचनाचे नियोजन करा.",
            "📅 वाढीचे टप्पे": "उगवण, फुटवे, कांडी वाढ, ओंबी बाहेर येणे, फुलोरा आणि दाणे भरणे.",
            "🌿 आंतरपीक": "गव्हासाठी पीक फेरपालट म्हणून कडधान्य पिकांचा विचार करता येतो.",
            "📊 उत्पादन व साठवणूक": "दाणे परिपक्व आणि कोरडे झाल्यावर काढणी करा. स्वच्छ व कोरड्या जागी साठवा.",
            "⚠️ महत्त्वाच्या सूचना": "योग्य वेळी पेरणी, तण नियंत्रण आणि पाण्याचे नियोजन करा.",
            "📚 कृषी योजना": "पीक विमा, बियाणे आणि कृषी यांत्रिकीकरण योजनांची माहिती तपासा."
        }
    }

    crop = st.selectbox(
        "🌱 पीक निवडा / Select Crop",
        ["-- पीक निवडा / Select Crop --"] + list(crop_data.keys()),
        key="crop_selection"
    )

    if crop != "-- पीक निवडा / Select Crop --":

        st.success("निवडलेले पीक / Selected Crop: " + crop)

        st.divider()

        for heading, information in crop_data[crop].items():

            with st.expander(heading, expanded=True):
                st.write(information)

        st.divider()

        st.caption(
            "टीप: ही प्राथमिक शैक्षणिक माहिती आहे. "
            "खतांचे प्रमाण, औषधोपचार आणि प्रत्यक्ष शेतीचे निर्णय "
            "माती परीक्षण व स्थानिक कृषी तज्ज्ञांच्या सल्ल्यानुसार घ्या."
        )


# FARMER RECORDS - ADMIN LOGIN PROTECTED
elif page == menu[5]:

    st.title("📋 " + page)

    st.subheader("🔐 Admin Login")

    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:

        with st.form("admin_login_form"):

            username = st.text_input("Admin Username")

            password = st.text_input(
                "Admin Password",
                type="password"
            )

            login = st.form_submit_button("Login")

            if login:

                if (
                    username == st.secrets["admin"]["username"]
                    and hmac.compare_digest(
                        password,
                        st.secrets["admin"]["password"]
                    )
                ):
                    st.session_state.admin_logged_in = True
                    st.success("Admin Login Successful!")
                    st.rerun()

                else:
                    st.error("चुकीचे Username किंवा Password!")

    else:

        st.success("Admin Login Successful!")

        if st.button("🔒 Logout"):

            st.session_state.admin_logged_in = False
            st.rerun()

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
                "🔍 शेतकरी शोधा / Search Farmer",
                key="search_farmer"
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

                # EDIT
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
                        value=float(farmer["Land (Acres)"]),
                        step=0.5
                    )

                    update = st.form_submit_button("Update Record")

                    if update:

                        if (
                            edit_name.strip()
                            and edit_mobile.isdigit()
                            and len(edit_mobile) == 10
                            and edit_land > 0
                        ):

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

                # DELETE
                st.subheader("🗑️ Delete Farmer Record")

                selected_id = st.selectbox(
                    "Select Farmer ID to Delete",
                    df["ID"].tolist(),
                    key="delete_farmer_id"
                )

                confirm = st.checkbox(
                    "मी ही नोंद डिलीट करण्यास सहमत आहे.",
                    key="confirm_delete"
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
elif page == menu[6]:

    st.title("ℹ️ " + page)

    st.markdown("## 🌱 Smart Farmer Weather & Crop Advisory")

    st.write(
        "Python, Streamlit आणि SQLite वापरून तयार केलेला "
        "COPA ITI शैक्षणिक प्रकल्प."
    )

    st.info("📅 Academic Year / शैक्षणिक वर्ष: 2026-2027")

    st.subheader("👨‍🎓 Project Team / प्रकल्प विद्यार्थी")

    students = [
        "Ritesh Dhakne",
        "Kunal Khare",
        "Prathamesh Aware",
    ]

    for i, student in enumerate(students, start=1):
        st.write(f"{i}. {student}")

    st.markdown("---")

    st.caption(
        "पीक मार्गदर्शन प्राथमिक स्वरूपाचे आहे. "
        "प्रत्यक्ष खत/औषध वापरण्यापूर्वी कृषी तज्ज्ञांचा सल्ला घ्या."
    )

    st.success("Thank You! 🌱")


# FOOTER
st.markdown("---")
st.caption("🌱 Smart Farmer Weather & Crop Advisory")

# BOTTOM NAVIGATION BUTTONS

st.markdown("---")

left, middle, right = st.columns(3)

with left:
    if st.session_state.page_index > 0:
        if st.button("⬅️ Back", use_container_width=True):
            st.session_state.page_index -= 1
            st.rerun()

with middle:
    if st.button("🏠 Home", use_container_width=True):
        st.session_state.page_index = 0
        st.rerun()

with right:
    if st.session_state.page_index < len(menu) - 1:
        if st.button("Next ➡️", use_container_width=True):
            st.session_state.page_index += 1
            st.rerun()
 
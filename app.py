from scam_model import check_scam
from database import init_db, save_history, get_history, register_user, login_user
import streamlit as st
import re
import io
from collections import Counter
from urllib.parse import urlparse
from PIL import Image, ImageDraw
import pytesseract
import PyPDF2

st.set_page_config(page_title="Safe Share AI", page_icon="🛡️")
init_db()
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #EFF6FF, #F8FAFC);
}
h1 {
    color: #1D4ED8;
    text-align: center;
}
.stButton > button {
    background: linear-gradient(90deg, #2563EB, #06B6D4);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 10px;
    font-weight: bold;
    width: 100%;
}
.stButton > button:hover {
    background: linear-gradient(90deg, #1D4ED8, #0891B2);
    color: white;
}
div[data-testid="stMetric"] {
    background: white;
    border-radius: 12px;
    padding: 15px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}
</style>
""", unsafe_allow_html=True)

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "history" not in st.session_state:
    st.session_state.history = []

if not st.session_state.logged_in:
    st.title("🛡️ Safe Share AI")
    st.write("Welcome! Share panna munnadi, oru nimisham check pannunga.")
    login_tab, register_tab = st.tabs(["🔐 Login", "📝 Register"])

    with login_tab:
        username = st.text_input("Username", key="login_user")
        show = st.checkbox("Password kaattu", key="show1")
        password = st.text_input("Password", type="default" if show else "password", key="login_pass")
        if st.button("Login", use_container_width=True):
            if login_user(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.rerun()
            else:
                st.error("Username illa password thappu! Account illana Register pannunga.")

    with register_tab:
        new_user = st.text_input("Pudhu Username", key="reg_user")
        show2 = st.checkbox("Password kaattu", key="show2")
        new_pass = st.text_input("Pudhu Password", type="default" if show2 else "password", key="reg_pass")
        if st.button("Register", use_container_width=True):
            if not new_user or not new_pass:
                st.warning("Username-um password-um podunga.")
            elif len(new_pass) < 6:
                st.warning("Password kammi la 6 letter irukanum.")
            elif register_user(new_user, new_pass):
                st.success("✅ Account ready! Ippo Login tab la login pannunga.")
            else:
                st.error("Indha username already iruku. Vera peru try pannunga.")
    st.stop()

st.title("🛡️ Safe Share AI")
st.write("Share panna munnadi check pannunga. Unga private data safe ah iruka nu paarunga.")

with st.sidebar:
    st.write(f"👋 Welcome, **{st.session_state.get('username', '')}**")
    st.header("Epdi use pannanum?")
    st.write("1. Purpose select pannunga")
    st.write("2. Text paste pannunga, illa screenshot / PDF upload pannunga")
    st.write("3. Check button click pannunga")
    st.write("4. Risk irundha, Safe Version ah share pannunga")
    st.write("---")
    st.write("**Kandupudikura data:**")
    st.write("Phone, Email, OTP, Aadhaar, PAN, ATM Card, Password, Bank Account, IFSC, UPI ID, Vehicle Number, Register Number, Date of Birth")
    st.write("---")
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

def check_text(text, purpose):
    risks = []
    allowed_found = []
    score = 0
    allowed = {
        "Resume": ["Phone Number", "Email"],
        "Assignment": ["Register Number"],
        "WhatsApp Status": [],
        "Instagram": [],
    }
    patterns = [
        (r"\b\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4}\b", "ATM Card Number", "ATM card number vechu unga bank la irundhu panam edukka try pannalam.", 40),
        (r"\b\d{4}\s\d{4}\s\d{4}\b", "Aadhaar Number", "Aadhaar number vechu unga identity ah misuse pannalam.", 35),
        (r"\b[A-Z]{5}\d{4}[A-Z]\b", "PAN Card Number", "PAN card number vechu unga peru la loan edukka try pannalam.", 35),
        (r"\b[A-Z]{4}0[A-Z0-9]{6}\b", "IFSC Code", "IFSC code-um account number-um serndha bank fraud panna mudiyum.", 20),
        (r"password\s*[:=]\s*\S+", "Password", "Password thericha, unga account ah vera yaarum open pannidalam.", 35),
        (r"\b[\w\.-]+@(okaxis|okhdfcbank|okicici|oksbi|paytm|ybl|upi)\b", "UPI ID", "UPI ID vechu unga bank details kandupudikka try pannalam.", 25),
        (r"[\w\.-]+@[\w\.-]+\.\w+", "Email", "Email vechu spam, fake link anupalam.", 15),
        (r"\b\d{2}[/-]\d{2}[/-]\d{4}\b", "Date of Birth", "Date of birth vechu unga account password guess pannalam.", 15),
        (r"\b[6-9]\d{9}\b", "Phone Number", "Phone number vechu spam call, scam varalam.", 20),
        (r"\b[A-Z]{2}\d{2}[A-Z]{1,2}\d{4}\b", "Vehicle Number", "Vehicle number vechu unga veedu address kandupudikka try pannalam.", 15),
        (r"\b\d{2}[A-Z]{2}\d{4}\b", "Register Number", "Register number vechu unga college details theriyalam.", 10),
        (r"\b\d{6}\b", "OTP", "OTP share panna, unga account ah vera yaarum open pannidalam.", 30),
        (r"\b\d{11,18}\b", "Bank Account Number", "Bank account number vechu fraud panna try pannalam.", 30),
    ]
    safe = text
    for pattern, name, reason, points in patterns:
        if re.search(pattern, safe, re.IGNORECASE):
            if name in allowed.get(purpose, []):
                allowed_found.append(name)
            else:
                risks.append((name, reason))
                score += points
                safe = re.sub(pattern, f"[{name} REMOVED]", safe, flags=re.IGNORECASE)
    return risks, min(score, 100), safe, allowed_found

def check_link(url):
    warnings = []
    score = 0
    if not url.startswith("http"):
        url = "http://" + url
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    if parsed.scheme != "https":
        warnings.append("Indha link HTTPS illa. Safe link la https irukum.")
        score += 20
    if re.match(r"^\d{1,3}(\.\d{1,3}){3}", domain):
        warnings.append("Website peru ku badhila number (IP address) iruku. Idhu scam link ah irukalam.")
        score += 30
    shorteners = ["bit.ly", "tinyurl", "t.co", "goo.gl", "cutt.ly", "rb.gy"]
    if any(s in domain for s in shorteners):
        warnings.append("Idhu short link. Ulla enna website iruku nu theriyadhu.")
        score += 25
    if "@" in url:
        warnings.append("Link la @ symbol iruku. Idha vechu unga kanna emaathalam.")
        score += 25
    if domain.count("-") >= 2:
        warnings.append("Website perula neraya '-' iruku. Fake website la ipdi irukum.")
        score += 15
    if domain.count(".") >= 3:
        warnings.append("Website perula neraya dots iruku. Original website maari kaata try pandraanga.")
        score += 15
    scam_words = ["free", "prize", "winner", "lottery", "gift", "claim", "reward", "offer", "kyc", "verify", "login", "bank", "update"]
    found_words = [w for w in scam_words if w in url.lower()]
    if found_words:
        warnings.append(f"Link la sandhegamaana varthaigal iruku: {', '.join(found_words)}")
        score += 10 * len(found_words)
    fake_brands = ["sbi", "hdfc", "icici", "paytm", "phonepe", "gpay", "amazon", "flipkart", "whatsapp", "instagram"]
    real_domains = ["sbi.co.in", "hdfcbank.com", "icicibank.com", "paytm.com", "phonepe.com", "pay.google.com", "amazon.in", "amazon.com", "flipkart.com", "whatsapp.com", "instagram.com"]
    for brand in fake_brands:
        if brand in domain and not any(domain.endswith(d) for d in real_domains):
            warnings.append(f"Link la '{brand}' peru iruku, aana idhu original {brand} website illa.")
            score += 35
            break
    return warnings, min(score, 100), domain

def show_result(text, purpose):
    risks, score, safe, allowed_found = check_text(text, purpose)
    st.session_state.history.append({
        "Purpose": purpose,
        "Risk Score": score,
        "Risks": [name for name, reason in risks],
    })
    save_history(purpose, f"Risk Score: {score}")
    for name in allowed_found:
        st.info(f"ℹ️ {name}: {purpose} ku idha share pannalam, prachana illa.")
    if risks:
        st.warning("⚠️ Risk iruku! Indha data kandupudichom:")
        st.metric("Risk Score", f"{score} / 100")
        for name, reason in risks:
            st.write(f"**{name}:** {purpose} ku idha share pannaadhinga")
            st.write(reason)
        st.subheader("Safe Version (idha copy panni share pannunga)")
        st.code(safe)
    else:
        st.success("✅ Safe! Risk edhuvum illa.")
        st.metric("Risk Score", "0 / 100")
        safe = text
    report = f"Safe Share AI - Risk Report\nPurpose: {purpose}\nRisk Score: {score} / 100\n\nRisks Found:\n"
    if risks:
        for name, reason in risks:
            report += f"- {name}: {reason}\n"
    else:
        report += "- Risk edhuvum illa\n"
    report += f"\nSafe Version:\n{safe}\n"
    st.download_button(
        label="📥 Risk Report Download Pannu",
        data=report,
        file_name="risk_report.txt",
        mime="text/plain",
        key=f"report_{len(st.session_state.history)}"
    )
    return risks, score, safe

def make_safe_image(image, purpose):
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    safe_image = image.copy()
    draw = ImageDraw.Draw(safe_image)
    for i, word in enumerate(data["text"]):
        if not word.strip():
            continue
        risks, score, safe, allowed_found = check_text(word, purpose)
        if risks:
            x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            draw.rectangle([x-2, y-2, x+w+2, y+h+2], fill="black")
    return safe_image

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📝 Text Check", "📸 Screenshot Check", "📄 PDF Check", "🔗 Link Check", "🤖 Scam Message (ML)", "📊 Dashboard"])

with tab1:
    purpose1 = st.selectbox("Purpose enna?", ["Assignment", "WhatsApp Status", "Instagram", "Resume"], key="p1")
    text = st.text_area("Text paste pannunga")
    if st.button("Check Pannu"):
        if text:
            show_result(text, purpose1)

with tab2:
    purpose2 = st.selectbox("Purpose enna?", ["Assignment", "WhatsApp Status", "Instagram", "Resume"], key="p2")
    uploaded = st.file_uploader("Screenshot upload pannunga", type=["png", "jpg", "jpeg"])
    if uploaded:
        image = Image.open(uploaded).convert("RGB")
        st.image(image, caption="Neenga upload panna screenshot")
        if st.button("Screenshot Check Pannu"):
            extracted = pytesseract.image_to_string(image)
            st.subheader("Screenshot la irundhu padicha text:")
            st.write(extracted)
            risks, score, safe = show_result(extracted, purpose2)
            if risks:
                st.subheader("Safe Screenshot (risk data maraichachu)")
                safe_image = make_safe_image(image, purpose2)
                st.image(safe_image, caption="Indha safe screenshot ah share pannunga")
                buffer = io.BytesIO()
                safe_image.save(buffer, format="PNG")
                st.download_button(
                    label="Safe Screenshot Download Pannu",
                    data=buffer.getvalue(),
                    file_name="safe_screenshot.png",
                    mime="image/png"
                )

with tab3:
    purpose3 = st.selectbox("Purpose enna?", ["Assignment", "WhatsApp Status", "Instagram", "Resume"], key="p3")
    pdf_file = st.file_uploader("PDF upload pannunga", type=["pdf"])
    if pdf_file:
        if st.button("PDF Check Pannu"):
            reader = PyPDF2.PdfReader(pdf_file)
            pdf_text = ""
            for page in reader.pages:
                pdf_text += (page.extract_text() or "") + "\n"
            st.write(f"Total pages: {len(reader.pages)}")
            if pdf_text.strip():
                risks, score, safe = show_result(pdf_text, purpose3)
            else:
                st.error("Indha PDF la text padikka mudiyala. Idhu scan panna PDF ah irukalam.")

with tab4:
    st.write("WhatsApp, SMS la vandha link ah inga paste panni check pannunga.")
    link = st.text_input("Link paste pannunga")
    if st.button("Link Check Pannu"):
        if link:
            warnings, score, domain = check_link(link)
            st.write(f"**Website:** {domain}")
            st.metric("Risk Score", f"{score} / 100")
            if score >= 50:
                st.error("🚨 Indha link romba danger! Click pannaadhinga.")
            elif score >= 20:
                st.warning("⚠️ Indha link sandhegama iruku. Careful ah irunga.")
            else:
                st.success("✅ Indha link la periya prachana theriyala.")
            for w in warnings:
                st.write(f"- {w}")
            st.session_state.history.append({
                "Purpose": "Link Check",
                "Risk Score": score,
                "Risks": ["Fake Link"] if score >= 20 else [],
            })
            save_history("Link Check", f"Risk Score: {score}")

with tab5:
    st.write("WhatsApp, SMS la vandha message ah paste pannunga. ML model adhu scam ah safe ah nu sollum.")
    msg = st.text_area("Message paste pannunga", key="scam_msg")
    if st.button("Check Message"):
        if msg:
            result, confidence = check_scam(msg)
            save_history("Scam Message (ML)", result)
            st.session_state.history.append({
                "Purpose": "Scam Message (ML)",
                "Risk Score": int(confidence) if result == "Scam" else 0,
                "Risks": ["Scam Message"] if result == "Scam" else [],
            })
            if result == "Scam":
                st.error(f"⚠️ Scam Message ({confidence}% sure)")
            else:
                st.success(f"✅ Safe Message ({confidence}% sure)")
        else:
            st.warning("Mudhal la message paste pannunga")

with tab6:
    st.subheader("📊 Dashboard")
    history = st.session_state.history
    if history:
        total = len(history)
        avg_score = sum(h["Risk Score"] for h in history) / total
        col1, col2 = st.columns(2)
        col1.metric("Total Checks", total)
        col2.metric("Average Risk Score", f"{avg_score:.0f} / 100")
        all_risks = []
        for h in history:
            all_risks.extend(h["Risks"])
        if all_risks:
            st.write("**Endha risk adhigama varudhu:**")
            st.bar_chart(dict(Counter(all_risks)))
    st.write("**🗄️ Database History:**")
    db_rows = get_history()
    if not db_rows:
        st.info("Innum check edhuvum pannala.")
    else:
        for check_type, result, date in db_rows:
            st.write(f"{date} | {check_type} | {result}")

st.write("---")
st.caption("Safe Share AI | Share panna munnadi, oru nimisham check pannunga.")

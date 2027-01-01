import streamlit as st
import re
import io
from collections import Counter
from PIL import Image, ImageDraw
import pytesseract
import PyPDF2

st.set_page_config(page_title="Safe Share AI", page_icon="🛡️")

if "history" not in st.session_state:
    st.session_state.history = []

st.title("🛡️ Safe Share AI")
st.write("Share panna munnadi check pannunga. Unga private data safe ah iruka nu paarunga.")

with st.sidebar:
    st.header("Epdi use pannanum?")
    st.write("1. Purpose select pannunga")
    st.write("2. Text paste pannunga, illa screenshot / PDF upload pannunga")
    st.write("3. Check button click pannunga")
    st.write("4. Risk irundha, Safe Version ah share pannunga")
    st.write("---")
    st.write("**Kandupudikura data:**")
    st.write("Phone, Email, OTP, Aadhaar, PAN, ATM Card, Password, Bank Account, IFSC, UPI ID, Vehicle Number, Register Number, Date of Birth")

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

def show_result(text, purpose):
    risks, score, safe, allowed_found = check_text(text, purpose)
    st.session_state.history.append({
        "Purpose": purpose,
        "Risk Score": score,
        "Risks": [name for name, reason in risks],
    })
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

tab1, tab2, tab3, tab4 = st.tabs(["📝 Text Check", "📸 Screenshot Check", "📄 PDF Check", "📊 Dashboard"])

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
                st.download_button(
                    label="Safe Text Download Pannu",
                    data=safe,
                    file_name="safe_version.txt",
                    mime="text/plain"
                )
            else:
                st.error("Indha PDF la text padikka mudiyala. Idhu scan panna PDF ah irukalam.")

with tab4:
    st.subheader("📊 Dashboard")
    history = st.session_state.history
    if not history:
        st.info("Innum check edhuvum pannala. Mudhal la Text, Screenshot, illa PDF check pannunga.")
    else:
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
        st.write("**Check History:**")
        for i, h in enumerate(history, 1):
            risks_text = ", ".join(h["Risks"]) if h["Risks"] else "Risk illa"
            st.write(f"{i}. {h['Purpose']} | Risk Score: {h['Risk Score']} | {risks_text}")

st.write("---")
st.caption("Safe Share AI | Share panna munnadi, oru nimisham check pannunga.")

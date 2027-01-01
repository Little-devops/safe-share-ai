from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

messages = [
    "Congratulations you won a prize claim now",
    "Your account will be blocked verify OTP now",
    "Free recharge offer click this link",
    "You won lottery send bank details",
    "Urgent update KYC otherwise account closed",
    "Get free money click here limited offer",
    "Your parcel is pending pay delivery charge",
    "Win iPhone free just enter card details",
    "Hi how are you",
    "Meeting at 10 am tomorrow",
    "Please send the project report",
    "Happy birthday have a great day",
    "Class is cancelled today",
    "Call me when you reach home",
    "Your order has been delivered",
    "Lunch ready come soon",
]
labels = [1,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0]  # 1=Scam, 0=Safe

vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(messages)
model = LogisticRegression()
model.fit(X, labels)

def check_scam(text):
    result = model.predict(vectorizer.transform([text]))[0]
    confidence = model.predict_proba(vectorizer.transform([text]))[0].max() * 100
    return ("Scam" if result == 1 else "Safe"), round(confidence, 1)


import streamlit as st
import requests

# ==========================================
# CONFIGURATION
# ==========================================

API_URL = "http://127.0.0.1:8000/api/v1/chat"

st.set_page_config(
    page_title="قانوني - المساعد القانوني المغربي",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


# ==========================================
# DESIGN CSS
# ==========================================

st.html("""
<style>

/* GLOBAL */

.stApp {
    background: #F5F8FC;
    color: #294B6B;
    direction: rtl;
}

.block-container {
    max-width: 1050px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

html, body, [class*="st-"] {
    font-family: Tahoma, Arial, sans-serif;
}

p, h1, h2, h3 {
    direction: rtl;
    text-align: right;
}

/* SIDEBAR */

section[data-testid="stSidebar"] {
    background: #E3EDF7;
    border-left: 1px solid #D1DFED;
    border-right: none;
}

section[data-testid="stSidebar"] > div {
    padding-top: 1.5rem;
}

section[data-testid="stSidebar"] * {
    direction: rtl;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 5px 28px;
}

.brand-icon {
    width: 48px;
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #315F8B;
    border-radius: 14px;
    color: white;
    font-size: 25px;
}

.brand-name {
    color: #244F78;
    font-size: 25px;
    font-weight: bold;
}

.brand-subtitle {
    color: #718BA6;
    font-size: 11px;
    margin-top: 4px;
}

.side-heading {
    color: #8298AE;
    font-size: 12px;
    font-weight: bold;
    margin: 22px 0 12px;
}

.side-item {
    padding: 12px;
    margin-bottom: 6px;
    border-radius: 10px;
    color: #436786;
    font-size: 12px;
}

.side-item.active {
    background: #D0E0F0;
    color: #244F78;
    font-weight: bold;
}

.side-info {
    padding: 14px;
    margin-top: 25px;
    background: #F3F7FB;
    border: 1px solid #D9E5F0;
    border-radius: 12px;
    color: #587895;
    font-size: 11px;
    line-height: 1.9;
}

/* BUTTONS */

.stButton > button {
    min-height: 43px;
    border-radius: 11px;
    border: 1px solid #D5E2EF;
    background: #EAF2F9;
    color: #315F8B;
    font-family: Tahoma, Arial, sans-serif;
    font-size: 12px;
    transition: 0.2s;
}

.stButton > button:hover {
    background: #D8E7F4;
    color: #244F78;
    border-color: #A9C4DE;
}

section[data-testid="stSidebar"] .stButton button[kind="primary"] {
    background: #315F8B;
    color: white;
    border: none;
}

/* HEADER */

.top-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 5px 0 20px;
    border-bottom: 1px solid #E1EAF2;
    margin-bottom: 25px;
}

.top-title {
    color: #244F78;
    font-size: 19px;
    font-weight: bold;
}

.top-subtitle {
    color: #8297AC;
    font-size: 11px;
    margin-top: 5px;
}

.top-status {
    display: inline-block;
    padding: 8px 13px;
    border-radius: 22px;
    color: #467653;
    background: #E7F2E9;
    font-size: 11px;
}

/* WELCOME CARD */

.welcome-panel {
    padding: 35px 32px;
    margin-bottom: 27px;
    border-radius: 19px;
    border: 1px solid #D8E6F2;
    background: linear-gradient(120deg, #E7F0F8, #D8E7F4);
}

.welcome-label {
    display: inline-block;
    padding: 8px 13px;
    border-radius: 22px;
    color: #315F8B;
    background: rgba(255,255,255,0.75);
    font-size: 11px;
}

.welcome-title {
    color: #244F78;
    font-size: 29px;
    font-weight: bold;
    margin: 18px 0 12px;
}

.welcome-description {
    color: #617F9B;
    font-size: 13px;
    line-height: 2;
}

/* SECTION */

.section-title {
    color: #244F78;
    font-size: 17px;
    font-weight: bold;
    margin: 20px 0 9px;
}

.section-subtitle {
    color: #8297AC;
    font-size: 11px;
    margin-bottom: 17px;
}

/* CHAT MESSAGES */

div[data-testid="stChatMessage"] {
    direction: rtl;
    text-align: right;
    border: 1px solid #E1EAF2;
    border-radius: 15px;
    padding: 14px;
    margin-bottom: 13px;
    background: white;
}

div[data-testid="stChatMessage"] p {
    direction: rtl;
    text-align: right;
    color: #456481;
    font-size: 13px;
    line-height: 1.9;
}

div[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
    direction: rtl;
    text-align: right;
}

/* CHAT INPUT */

div[data-testid="stChatInput"] {
    direction: rtl;
}

div[data-testid="stChatInput"] textarea {
    direction: rtl;
    text-align: right;
    color: #345978;
    background: white;
    border: 1px solid #D4E1EE;
    border-radius: 15px;
    font-family: Tahoma, Arial, sans-serif;
    font-size: 13px;
}

div[data-testid="stChatInput"] textarea:focus {
    border-color: #7FA6CC;
    box-shadow: 0 0 0 1px #7FA6CC;
}

div[data-testid="stChatInput"] button {
    background: #315F8B;
    color: white;
    border-radius: 10px;
}

/* RESPONSIVE */

@media (max-width: 650px) {
    .block-container {
        padding: 1rem 1rem 2rem;
    }

    .welcome-panel {
        padding: 23px 18px;
    }

    .welcome-title {
        font-size: 22px;
    }

    .top-title {
        font-size: 15px;
    }
}

</style>
""")


# ==========================================
# BACKEND CONNECTION
# ==========================================

def get_bot_response(question: str) -> str:

    try:
        response = requests.post(
            API_URL,
            json={"message": question},
            timeout=(5, 90)
        )

        response.raise_for_status()

        data = response.json()

        answer = data.get("response") or data.get("answer")

        if not answer:
            return "لم يرجع الخادم إجابة نصية."

        return str(answer)

    except requests.exceptions.ConnectionError:
        return (
            "تعذر الاتصال بالخادم. "
            "يرجى التأكد من تشغيل FastAPI."
        )

    except requests.exceptions.Timeout:
        return "استغرق الخادم وقتاً طويلاً للإجابة."

    except requests.exceptions.HTTPError:
        return "حدث خطأ أثناء معالجة السؤال في الخادم."

    except (requests.exceptions.RequestException, ValueError):
        return "حدث خطأ أثناء إرسال السؤال. يرجى المحاولة مرة أخرى."


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.html("""
    <div class="brand">
        <div class="brand-icon">⚖</div>
        <div>
            <div class="brand-name">قانوني</div>
            <div class="brand-subtitle">
                المساعد القانوني المغربي
            </div>
        </div>
    </div>
    """)

    if st.button(
        "＋  محادثة جديدة",
        type="primary",
        width="stretch"
    ):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

    st.markdown("### القائمة الرئيسية")

    st.markdown(
        '<div class="side-item active">💬 &nbsp; المساعد القانوني</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-item">📚 &nbsp; قانون الشغل</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-item">📄 &nbsp; المراجع القانونية</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-item">🕘 &nbsp; سجل المحادثات</div>',
        unsafe_allow_html=True
    )

    st.html("""
    <div class="side-info">
        <strong>نبذة عن قانوني</strong><br>
        مساعدك لفهم قانون الشغل المغربي
        والإجابة عن الأسئلة المتعلقة بحقوق الأجراء.
    </div>
    """)


# ==========================================
# HEADER
# ==========================================

header_left, header_right = st.columns([4, 1])

with header_left:
    st.markdown(
        '<div class="top-title">المساعد القانوني</div>'
        '<div class="top-subtitle">مرحباً بك في منصة قانوني</div>',
        unsafe_allow_html=True
    )

with header_right:
    st.markdown(
        '<div class="top-status">● المساعد متاح</div>',
        unsafe_allow_html=True
    )

st.markdown("---")


# ==========================================
# WELCOME PAGE
# ==========================================

suggestions = [
    "ما هي حقوق الأجير في المغرب؟",
    "كيف يتم حساب الساعات الإضافية؟",
    "ما هي شروط إنهاء عقد الشغل؟"
]

if not st.session_state.messages:

    st.html("""
    <div class="welcome-panel">
        <div class="welcome-label">
            ✨ مساعدك القانوني الذكي
        </div>

        <div class="welcome-title">
            مرحباً بك في قانوني
        </div>

        <div class="welcome-description">
            مساعدك لفهم قانون الشغل المغربي.
            اطرح سؤالك باللغة العربية،
            وسنساعدك في الوصول إلى المعلومات القانونية.
        </div>
    </div>
    """)

    st.markdown(
        '<div class="section-title">كيف يمكنني مساعدتك اليوم؟</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-subtitle">اختر سؤالاً مقترحاً أو اكتب سؤالك الخاص.</div>',
        unsafe_allow_html=True
    )

    columns = st.columns(3)

    for index, column in enumerate(columns):

        with column:

            if st.button(
                suggestions[index],
                key=f"suggestion_{index}",
                width="stretch"
            ):
                st.session_state.pending_prompt = suggestions[index]
                st.rerun()


# ==========================================
# DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.messages:

    if message["role"] == "user":

        with st.chat_message("user", avatar="👤"):
            st.markdown("**أنت**")
            st.markdown(message["content"])

    else:

        with st.chat_message("assistant", avatar="⚖️"):
            st.markdown("**قانوني**")
            st.markdown(message["content"])


# ==========================================
# CHAT INPUT
# ==========================================

typed_prompt = st.chat_input(
    "اكتب سؤالك القانوني هنا..."
)

pending_prompt = st.session_state.pending_prompt

user_prompt = pending_prompt or typed_prompt

if user_prompt:

    st.session_state.pending_prompt = None

    st.session_state.messages.append({
        "role": "user",
        "content": user_prompt
    })

    with st.spinner("جاري إعداد الإجابة..."):

        bot_answer = get_bot_response(user_prompt)

    st.session_state.messages.append({
        "role": "assistant",
        "content": bot_answer
    })

    st.rerun()

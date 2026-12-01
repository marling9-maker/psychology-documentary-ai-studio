import streamlit as st

st.set_page_config(
    page_title="Psychology Documentary AI Studio",
    page_icon="🧠",
    layout="wide",
)

st.title("🧠 Psychology Documentary AI Studio")
st.caption("A bilingual workspace for planning and producing psychology documentaries.")

with st.sidebar:
    st.header("Settings")
    interface_language = st.selectbox(
        "Interface language / အသုံးပြုမည့်ဘာသာစကား",
        ["Both / နှစ်မျိုးလုံး", "English", "မြန်မာ"],
        index=0,
    )
    content_language = st.selectbox(
        "Content language / အကြောင်းအရာဘာသာစကား",
        ["Both / နှစ်မျိုးလုံး", "English", "မြန်မာ"],
        index=0,
    )
    voice_language = st.selectbox(
        "AI voice language / အသံဘာသာစကား",
        ["English + Burmese", "English", "Burmese"],
        index=0,
    )

if interface_language == "မြန်မာ":
    st.subheader("Psychology Documentary ဖန်တီးရေး Studio")
    st.write("ဗီဒီယိုအကြောင်းအရာ စိတ်ကူးများ၊ သုတေသန၊ Script၊ AI အသံနှင့် Stock Media များကို စီစဉ်ရန် အခြေခံ App ဖြစ်ပါတယ်။")
else:
    st.subheader("Your documentary production workspace")
    st.write("Start with a topic, then use the production modules below as they are added.")

topic = st.text_input(
    "Documentary topic / ဗီဒီယိုခေါင်းစဉ်",
    placeholder="e.g. Why do we feel lonely even when surrounded by people?",
)

col1, col2 = st.columns(2)
with col1:
    st.selectbox(
        "Target content language",
        ["English", "Burmese", "English + Burmese"],
        index=2 if content_language.startswith("Both") else (1 if content_language == "မြန်မာ" else 0),
    )
with col2:
    st.selectbox("Voice language", ["English + Burmese", "English", "Burmese"], index=0)

st.divider()
st.subheader("Production modules")
modules = [
    ("💡 Idea Finder", "Discover and organize documentary ideas."),
    ("🔎 Research Desk", "Collect facts, sources, and trend notes."),
    ("✍️ Script Writer", "Create structured documentary scripts."),
    ("🎙️ AI Voice", "Prepare narration for English or Burmese voice workflows."),
    ("🎬 Stock Media Finder", "Plan suitable stock video and image searches."),
]
for title, description in modules:
    with st.expander(title):
        st.write(description)
        st.info("This module is a starter placeholder. Real integrations will be added in later development stages.")

if st.button("Create project draft", type="primary"):
    if not topic.strip():
        st.warning("Please enter a documentary topic first.")
    else:
        st.success("Project topic saved for this session.")
        st.write({"topic": topic.strip(), "content_language": content_language, "voice_language": voice_language})

st.caption("Starter version only — research, script generation, voice generation, and stock-media integrations are not connected yet.")

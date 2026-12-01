import streamlit as st
import json
from datetime import datetime

st.set_page_config(
    page_title="Psychology Documentary AI Studio",
    page_icon="🧠",
    layout="wide",
)

st.title("🧠 Psychology Documentary AI Studio")
st.caption("A bilingual workspace for planning psychology documentaries.")

# ----------------------------
# Session state
# ----------------------------
if "saved_project" not in st.session_state:
    st.session_state.saved_project = None
if "idea_results" not in st.session_state:
    st.session_state.idea_results = None

# ----------------------------
# Language settings
# ----------------------------
with st.sidebar:
    st.header("Settings / သတ်မှတ်ချက်များ")
    interface_language = st.selectbox(
        "Interface language / အသုံးပြုမည့်ဘာသာစကား",
        ["Both / နှစ်မျိုးလုံး", "English", "မြန်မာ"],
        index=0,
    )
    content_language = "Both / နှစ်မျိုးလုံး"
    voice_language = "English + Burmese"

if interface_language == "မြန်မာ":
    st.subheader("စိတ်ပညာ Documentary ဖန်တီးရေး Studio")
    st.write("Topic ထည့်ပြီး Project Draft သိမ်းဆည်းပါ။ ထို့နောက် Documentary Idea များ စီစဉ်နိုင်ပါတယ်။")
else:
    st.subheader("Your documentary production workspace")
    st.write("Enter a topic, save your project draft, and build documentary ideas.")

topic = st.text_input(
    "1. Documentary topic / ဗီဒီယိုခေါင်းစဉ်",
    placeholder="e.g. Why do we feel lonely even when surrounded by people?",
)

# Topic comes first, followed by the two language choices.
col1, col2 = st.columns(2)
with col1:
    st.selectbox(
        "2. Target content language / အကြောင်းအရာဘာသာစကား",
        ["English", "Burmese", "English + Burmese"],
        index=2 if content_language.startswith("Both") else (1 if content_language == "မြန်မာ" else 0),
        key="target_content_language",
    )
with col2:
    st.selectbox(
        "3. Voice language / အသံဘာသာစကား",
        ["English + Burmese", "English", "Burmese"],
        index=["English + Burmese", "English", "Burmese"].index(voice_language),
        key="target_voice_language",
    )

content_choice = st.session_state.target_content_language
voice_choice = st.session_state.target_voice_language

def make_ideas(subject):
    # Transparent, template-based planning. No unsupported research claims are made.
    return [
        {
            "number": 1,
            "title_en": f"The Hidden Psychology Behind {subject}",
            "title_my": f"{subject} နောက်ကွယ်က စိတ်ပညာ",
            "hook_en": f"What is happening inside the human mind when people experience {subject.lower()}?",
            "hook_my": f"{subject} ကို ကြုံတွေ့ရတဲ့အခါ လူ့စိတ်ထဲမှာ ဘာတွေဖြစ်ပျက်နေတာလဲ။",
            "focus_en": "Introduce the experience, explain possible psychological mechanisms, and connect them to everyday life.",
            "focus_my": "အတွေ့အကြုံကို မိတ်ဆက်ပြီး ဖြစ်နိုင်သည့် စိတ်ပညာဆိုင်ရာ လုပ်ငန်းစဉ်များကို နေ့စဉ်ဘဝနှင့် ချိတ်ဆက်ရှင်းပြပါ။",
            "outline_en": ["A relatable opening story", "What the experience means", "Possible psychological explanations", "Everyday examples", "Practical closing reflection"],
            "outline_my": ["ရင်းနှီးလွယ်သော အဖွင့်ဇာတ်လမ်း", "အတွေ့အကြုံ၏ အဓိပ္ပာယ်", "ဖြစ်နိုင်သည့် စိတ်ပညာရှင်းလင်းချက်များ", "နေ့စဉ်ဘဝ ဥပမာများ", "လက်တွေ့အသုံးချနိုင်သော နိဂုံးချုပ်"],
            "verify_en": ["Define the key term using a reliable psychology source.", "Check whether the proposed mechanisms are supported by peer-reviewed research.", "Avoid presenting one explanation as true for everyone."],
            "verify_my": ["ယုံကြည်စိတ်ချရသော စိတ်ပညာရင်းမြစ်ဖြင့် အဓိကဝေါဟာရကို အဓိပ္ပာယ်ဖွင့်ပါ။", "ဖော်ပြမည့် စိတ်ပညာရှင်းလင်းချက်များကို သုတေသနစာတမ်းများဖြင့် စစ်ဆေးပါ။", "ရှင်းလင်းချက်တစ်မျိုးတည်းကို လူတိုင်းအတွက် မှန်ကန်သကဲ့သို့ မဖော်ပြပါနှင့်။"],
        },
        {
            "number": 2,
            "title_en": f"5 Misunderstandings About {subject}",
            "title_my": f"{subject} နှင့်ပတ်သက်သော အထင်မှားမှု ၅ ခု",
            "hook_en": f"We often misunderstand {subject}. Which beliefs are supported by evidence, and which are not?",
            "hook_my": f"{subject} အကြောင်း ကျွန်ုပ်တို့ အထင်မှားနေတတ်ပါတယ်။ ဘယ်အယူအဆတွေက သက်သေအထောက်အထားရှိပြီး ဘယ်အယူအဆတွေက မရှိတာလဲ။",
            "focus_en": "Separate popular assumptions from evidence and explain uncertainty clearly.",
            "focus_my": "လူကြားများသော အယူအဆများနှင့် သက်သေအထောက်အထားရှိသော အချက်များကို ခွဲခြားပြီး မသေချာမှုများကို ရှင်းလင်းဖော်ပြပါ။",
            "outline_en": ["Present a common belief", "Explain why it sounds convincing", "Review what evidence says", "Show limitations and exceptions", "Summarize what viewers should remember"],
            "outline_my": ["လူအများယုံကြည်သော အယူအဆတစ်ခုကို တင်ပြပါ", "ယုံကြည်စရာကောင်းသည့် အကြောင်းရင်းကို ရှင်းပြပါ", "သုတေသနအထောက်အထားကို သုံးသပ်ပါ", "ကန့်သတ်ချက်နှင့် ခြွင်းချက်များကို ဖော်ပြပါ", "မှတ်သားသင့်သည့် အချက်များကို ချုပ်ဆိုပါ"],
            "verify_en": ["Do not label a belief a myth without checking evidence.", "Use more than one credible source for disputed claims.", "Include context, sample limitations, and date where relevant."],
            "verify_my": ["အထောက်အထားမစစ်ဆေးဘဲ အယူအဆတစ်ခုကို ဒဏ္ဍာရီဟု မသတ်မှတ်ပါနှင့်။", "အငြင်းပွားဖွယ် အဆိုများအတွက် ယုံကြည်စိတ်ချရသော ရင်းမြစ်တစ်ခုထက်ပို၍ အသုံးပြုပါ။", "လိုအပ်သည့်အခါ သုတေသန၏ ကန့်သတ်ချက်နှင့် ထုတ်ဝေသည့်နှစ်ကို ဖော်ပြပါ။"],
        },
        {
            "number": 3,
            "title_en": f"How {subject} Can Affect Everyday Decisions",
            "title_my": f"{subject} က နေ့စဉ်ဆုံးဖြတ်ချက်များအပေါ် ဘယ်လိုသက်ရောက်နိုင်သလဲ",
            "hook_en": f"Could this experience be influencing choices you make without noticing?",
            "hook_my": "သတိမထားမိဘဲ ဒီအတွေ့အကြုံက သင့်ဆုံးဖြတ်ချက်တွေကို လွှမ်းမိုးနေနိုင်ပါသလား။",
            "focus_en": "Explore real-life situations, behavior patterns, and helpful questions viewers can ask themselves.",
            "focus_my": "လက်တွေ့ဘဝအခြေအနေများ၊ အပြုအမူပုံစံများနှင့် မိမိကိုယ်ကို ပြန်မေးနိုင်သည့် မေးခွန်းများကို လေ့လာပါ။",
            "outline_en": ["A daily-life scenario", "The decision-making process", "Relevant psychological concepts", "A balanced example", "Reflective questions"],
            "outline_my": ["နေ့စဉ်ဘဝအခြေအနေတစ်ခု", "ဆုံးဖြတ်ချက်ချသည့် လုပ်ငန်းစဉ်", "သက်ဆိုင်ရာ စိတ်ပညာအယူအဆများ", "မျှတသော ဥပမာတစ်ခု", "ပြန်လည်စဉ်းစားရန် မေးခွန်းများ"],
            "verify_en": ["Distinguish correlation from causation.", "Check whether findings apply beyond the study sample.", "Avoid diagnosing viewers or giving personal treatment advice."],
            "verify_my": ["ဆက်စပ်မှုနှင့် အကြောင်းရင်းဖြစ်မှုကို ခွဲခြားပါ။", "သုတေသနရလဒ်ကို လေ့လာမှုအုပ်စုအပြင် အခြားသူများထံ အသုံးချနိုင်မှုကို စစ်ဆေးပါ။", "ကြည့်ရှုသူများကို ရောဂါသတ်မှတ်ခြင်း သို့မဟုတ် ကိုယ်ပိုင်ကုသမှုအကြံပေးခြင်း မပြုပါနှင့်။"],
        },
        {
            "number": 4,
            "title_en": f"The Science and Limits of What We Know About {subject}",
            "title_my": f"{subject} အကြောင်း သိပ္ပံနည်းကျ သိရှိထားသည့်အရာများနှင့် ကန့်သတ်ချက်များ",
            "hook_en": f"What does science actually know about this topic—and what remains uncertain?",
            "hook_my": "ဒီအကြောင်းအရာနဲ့ပတ်သက်ပြီး သိပ္ပံပညာက ဘာတွေကို အမှန်တကယ် သိထားပြီး ဘာတွေက မသေချာသေးတာလဲ။",
            "focus_en": "Build an evidence-led documentary that explains study quality, competing explanations, and unanswered questions.",
            "focus_my": "သုတေသနအရည်အသွေး၊ အခြားဖြစ်နိုင်သည့် ရှင်းလင်းချက်များနှင့် အဖြေမရသေးသော မေးခွန်းများကို အထောက်အထားအခြေခံ၍ ရှင်းပြပါ။",
            "outline_en": ["The central research question", "Key terms and background", "What stronger studies suggest", "Limitations and disagreements", "Open questions"],
            "outline_my": ["အဓိက သုတေသနမေးခွန်း", "ဝေါဟာရနှင့် နောက်ခံအကြောင်းအရာ", "ခိုင်မာသော သုတေသနများက ညွှန်ပြသည့်အချက်များ", "ကန့်သတ်ချက်နှင့် သဘောထားကွဲလွဲမှုများ", "အဖြေမရသေးသော မေးခွန်းများ"],
            "verify_en": ["Prioritize systematic reviews and peer-reviewed studies.", "Check publication dates and retractions.", "Report uncertainty and avoid overstating conclusions."],
            "verify_my": ["Systematic Review နှင့် peer-reviewed သုတေသနများကို ဦးစားပေးပါ။", "ထုတ်ဝေသည့်ရက်စွဲနှင့် ပြန်လည်ရုပ်သိမ်းထားမှုရှိမရှိ စစ်ဆေးပါ။", "မသေချာမှုများကို ဖော်ပြပြီး ရလဒ်ကို ပိုမိုချဲ့ကားမပြောပါနှင့်။"],
        },
        {
            "number": 5,
            "title_en": f"A Human Story About {subject}",
            "title_my": f"{subject} ကို လူ့ဘဝဇာတ်လမ်းတစ်ခုမှတစ်ဆင့် လေ့လာခြင်း",
            "hook_en": f"Imagine someone facing this experience. What might they feel, think, and need?",
            "hook_my": f"ဒီအတွေ့အကြုံကို ရင်ဆိုင်နေရသူတစ်ဦးကို စိတ်ကူးကြည့်ပါ။ သူ ဘယ်လိုခံစား၊ တွေးခေါ်ပြီး ဘာတွေလိုအပ်နိုင်မလဲ။",
            "focus_en": "Use a clearly labeled fictional composite story to introduce research without pretending it is a real case.",
            "focus_my": "သုတေသနအကြောင်းအရာကို မိတ်ဆက်ရန် စိတ်ကူးယဉ်ပေါင်းစပ်ဇာတ်လမ်းကို အသုံးပြုပြီး ဖြစ်ရပ်မှန်ဟု မဖော်ပြပါနှင့်။",
            "outline_en": ["Introduce a fictional character", "Show the challenge", "Connect to established concepts", "Explore supportive responses", "End with empathy and a takeaway"],
            "outline_my": ["စိတ်ကူးယဉ်ဇာတ်ကောင်ကို မိတ်ဆက်ပါ", "ကြုံတွေ့ရသော အခက်အခဲကို ပြပါ", "အတည်ပြုထားသော အယူအဆများနှင့် ချိတ်ဆက်ပါ", "အထောက်အကူဖြစ်နိုင်သော တုံ့ပြန်မှုများကို လေ့လာပါ", "စာနာမှုနှင့် မှတ်သားစရာတစ်ခုဖြင့် အဆုံးသတ်ပါ"],
            "verify_en": ["Clearly label fictional or composite scenes.", "Do not invent quotations from real researchers.", "Use sources for every factual psychological claim."],
            "verify_my": ["စိတ်ကူးယဉ် သို့မဟုတ် ပေါင်းစပ်ဇာတ်ဝင်ခန်းဖြစ်ကြောင်း ရှင်းလင်းဖော်ပြပါ။", "တကယ့်သုတေသီများ၏ ကိုးကားစကားများကို မတီထွင်ပါနှင့်။", "စိတ်ပညာဆိုင်ရာ အချက်အလက်တိုင်းအတွက် ရင်းမြစ်အသုံးပြုပါ။"],
        },
    ]

def show_list(items):
    for item in items:
        st.markdown(f"- {item}")

# Save draft
left, right = st.columns(2)
with left:
    if st.button("Create Project Draft / Project သိမ်းမည်", use_container_width=True):
        if not topic.strip():
            st.warning("Please enter a topic first / Topic အရင်ထည့်ပါ။")
        else:
            st.session_state.saved_project = {
                "topic": topic.strip(),
                "content_language": content_choice,
                "voice_language": voice_choice,
                "created_at": datetime.now().isoformat(timespec="minutes"),
            }
            st.success("Project Topic Saved / Project သိမ်းဆည်းပြီးပါပြီ။")

with right:
    if st.button("Generate Ideas / Idea ၅ ခုဖန်တီးမည်", type="primary", use_container_width=True):
        if not topic.strip():
            st.warning("Please enter a topic first / Topic အရင်ထည့်ပါ။")
        else:
            st.session_state.idea_results = make_ideas(topic.strip())
            st.success("Five documentary idea plans are ready / Documentary Idea ၅ ခု ပြင်ဆင်ပြီးပါပြီ။")

if st.session_state.saved_project:
    with st.expander("Saved Project Draft / သိမ်းထားသော Project", expanded=False):
        st.json(st.session_state.saved_project)

# Display ideas according to the selected content language.
if st.session_state.idea_results:
    st.divider()
    st.header("💡 Idea Finder — Results")
    st.info(
        "This first Ideas version uses transparent planning templates. "
        "It does not yet use a live AI model or web research. Verify all factual claims in the Research Desk before scripting."
        if content_choice == "English"
        else
        "ဒီ Ideas Version မှာ စီစဉ်ရေး Template များကို အသုံးပြုထားပါတယ်။ Live AI Model သို့မဟုတ် Web Research မချိတ်ဆက်ရသေးပါ။ Script မရေးမီ Research Desk မှာ အချက်အလက်အားလုံးကို စစ်ဆေးပါ။"
    )

    for idea in st.session_state.idea_results:
        with st.expander(f"Idea {idea['number']}: " + (
            idea["title_en"] if content_choice == "English" else
            idea["title_my"] if content_choice == "Burmese" else
            idea["title_en"] + " / " + idea["title_my"]
        ), expanded=(idea["number"] == 1)):
            if content_choice in ("English", "English + Burmese"):
                st.markdown("**Video title**")
                st.write(idea["title_en"])
                st.markdown("**Opening hook**")
                st.write(idea["hook_en"])
                st.markdown("**Main focus**")
                st.write(idea["focus_en"])
                st.markdown("**Suggested structure**")
                show_list(idea["outline_en"])
                st.markdown("**Research checks before scripting**")
                show_list(idea["verify_en"])
            if content_choice in ("Burmese", "English + Burmese"):
                st.markdown("**ဗီဒီယိုခေါင်းစဉ်**")
                st.write(idea["title_my"])
                st.markdown("**အဖွင့် Hook**")
                st.write(idea["hook_my"])
                st.markdown("**အဓိကဆွေးနွေးမည့်အကြောင်းအရာ**")
                st.write(idea["focus_my"])
                st.markdown("**အကြံပြုဇာတ်လမ်းဖွဲ့စည်းပုံ**")
                show_list(idea["outline_my"])
                st.markdown("**Script မရေးမီ စစ်ဆေးရန်**")
                show_list(idea["verify_my"])

    export_data = {
        "project": {
            "topic": topic.strip(),
            "content_language": content_choice,
            "voice_language": voice_choice,
        },
        "ideas": st.session_state.idea_results,
        "note": "Template-based planning only; factual claims require independent research and citations.",
    }
    st.download_button(
        "Download Ideas (JSON)",
        data=json.dumps(export_data, ensure_ascii=False, indent=2),
        file_name="documentary_ideas.json",
        mime="application/json",
        use_container_width=True,
    )

st.divider()
st.subheader("Production modules / ထုတ်လုပ်ရေးအပိုင်းများ")
modules = [
    ("🔎 Research Desk", "Research source collection and claim verification will be added in the next stage."),
    ("✍️ Script Writer", "Evidence-based documentary script generation will be added after Research Desk."),
    ("🎙️ AI Voice", "Voice generation depends on a supported free voice engine and language quality testing."),
    ("🎬 Stock Media Finder", "Stock footage and image search links will be added with license checks."),
]
for title, description in modules:
    with st.expander(title):
        st.write(description)

st.caption(
    "Version 2: Project draft + template-based Idea Finder. Research, AI script generation, TTS audio generation, and stock-media integrations are not connected yet."
)

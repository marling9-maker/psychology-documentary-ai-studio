import streamlit as st
import json
import re
import uuid
import zipfile
import io
from datetime import datetime, timedelta
from urllib.parse import quote_plus

try:
    from supabase import create_client
except Exception:
    create_client = None

st.set_page_config(
    page_title="Psychology Documentary AI Studio V3",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

APP_VERSION = "3.0.0"
DEFAULT_DATA = {
    "topic": "",
    "title": "",
    "content_language": "English + Burmese",
    "voice_language": "English + Burmese",
    "documentary_style": "Hybrid (Cinematic + Educational)",
    "research_mode": "Standard",
    "workflow_mode": "Step-by-step",
    "selected_idea": None,
    "ideas": [],
    "research_sources": [],
    "claims": [],
    "script": "",
    "scenes": [],
    "voice_notes": "",
    "media_plan": "",
    "subtitles_en": "",
    "subtitles_my": "",
    "qc": {},
    "publishing": {},
    "notes": "",
    "favorite": False,
    "archived": False,
}

def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")

def init_state():
    defaults = {
        "user": None,
        "supabase": None,
        "active_project": DEFAULT_DATA.copy(),
        "active_project_id": None,
        "project_list": [],
        "notice": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_state()

def get_supabase():
    if create_client is None:
        return None
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_PUBLISHABLE_KEY", "")
        if url and key:
            return create_client(url, key)
    except Exception:
        return None
    return None

def auth_panel():
    client = get_supabase()
    st.session_state.supabase = client
    if client is None:
        st.warning(
            "Supabase ချိတ်ဆက်မှု မရသေးပါ။ Secrets ထဲတွင် SUPABASE_URL နှင့် "
            "SUPABASE_PUBLISHABLE_KEY ရှိမရှိ စစ်ဆေးပါ။ အကောင့်မဝင်ဘဲ စမ်းသပ်သုံးနိုင်သော်လည်း "
            "Cloud Project Library ကို မသုံးနိုင်ပါ။"
        )
        return
    if st.session_state.user:
        user = st.session_state.user
        st.sidebar.success("Signed in")
        st.sidebar.caption(user.get("email", "Account"))
        if st.sidebar.button("Sign out", use_container_width=True):
            try:
                client.auth.sign_out()
            except Exception:
                pass
            st.session_state.user = None
            st.session_state.project_list = []
            st.session_state.active_project_id = None
            st.rerun()
        return
    st.sidebar.subheader("🔐 Account")
    mode = st.sidebar.radio("Account action", ["Sign in", "Create account"], horizontal=False)
    email = st.sidebar.text_input("Email", key="auth_email")
    password = st.sidebar.text_input("Password", type="password", key="auth_password")
    st.sidebar.caption(f"Debug: email={bool(email.strip())}, password={bool(password)}")
    if mode == "Sign in":
        if st.sidebar.button("Sign in", type="primary", use_container_width=True):
            try:
                result = client.auth.sign_in_with_password({"email": email, "password": password})
                st.session_state.user = {
                    "id": result.user.id,
                    "email": result.user.email,
                }
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"Sign-in failed: {e}")
    else:
        if st.sidebar.button("Create account", type="primary", use_container_width=True):
            try:
                result = client.auth.sign_up({"email": email, "password": password})
                if result.user and getattr(result, "session", None):
                    st.session_state.user = {
                        "id": result.user.id,
                        "email": result.user.email,
                    }
                    st.rerun()
                else:
                    st.sidebar.success("Account created. Check your email to confirm, then sign in.")
            except Exception as e:
                st.sidebar.error(f"Sign-up failed: {e}")

def db_ready():
    return st.session_state.supabase is not None and st.session_state.user is not None

def clean_project(data):
    out = DEFAULT_DATA.copy()
    out.update(data or {})
    return out

def refresh_projects():
    if not db_ready():
        return
    try:
        result = (
            st.session_state.supabase.table("projects")
            .select("id,title,topic,content_language,voice_language,data,created_at,updated_at")
            .order("updated_at", desc=True)
            .execute()
        )
        st.session_state.project_list = result.data or []
    except Exception as e:
        st.warning(
            "Project Library ကို ဖတ်မရပါ။ Supabase ထဲတွင် projects table နှင့် RLS policies "
            f"ပြင်ဆင်ထားခြင်းရှိမရှိ စစ်ဆေးပါ။ အသေးစိတ်: {e}"
        )

def save_project():
    data = clean_project(st.session_state.active_project)
    data["updated_at_local"] = now_iso()
    payload = {
        "title": (data.get("title") or data.get("topic") or "Untitled project")[:180],
        "topic": data.get("topic", ""),
        "content_language": data.get("content_language", ""),
        "voice_language": data.get("voice_language", ""),
        "data": data,
        "updated_at": now_iso(),
    }
    if db_ready():
        try:
            if st.session_state.active_project_id:
                (
                    st.session_state.supabase.table("projects")
                    .update(payload)
                    .eq("id", st.session_state.active_project_id)
                    .execute()
                )
            else:
                payload["user_id"] = st.session_state.user["id"]
                result = st.session_state.supabase.table("projects").insert(payload).execute()
                if result.data:
                    st.session_state.active_project_id = result.data[0]["id"]
            refresh_projects()
            st.success("Project ကို Cloud Library ထဲ သိမ်းပြီးပါပြီ။")
            return
        except Exception as e:
            st.error(f"Cloud save မအောင်မြင်ပါ: {e}")
            return
    st.session_state.active_project = data
    st.success("ဒီ Session အတွင်း Project ကို သိမ်းထားပါပြီ။ Cloud မှာ သိမ်းရန် Sign in ဝင်ပါ။")

def load_project(row):
    st.session_state.active_project_id = row.get("id")
    st.session_state.active_project = clean_project(row.get("data", {}))
    st.rerun()

def delete_project(project_id):
    try:
        st.session_state.supabase.table("projects").delete().eq("id", project_id).execute()
        refresh_projects()
        if st.session_state.active_project_id == project_id:
            st.session_state.active_project_id = None
            st.session_state.active_project = DEFAULT_DATA.copy()
        st.success("Project deleted.")
    except Exception as e:
        st.error(f"Delete failed: {e}")

def make_ideas(topic, lang):
    t = topic.strip()
    templates = [
        {
            "title_en": f"The Hidden Psychology Behind {t}",
            "title_my": f"{t} နောက်ကွယ်က ဖုံးကွယ်နေသော စိတ်ပညာ",
            "hook_en": f"What may be happening in the human mind when people experience {t.lower()}?",
            "hook_my": f"{t} ကို ကြုံတွေ့ရတဲ့အခါ လူ့စိတ်ထဲမှာ ဘာတွေဖြစ်ပျက်နေနိုင်သလဲ။",
            "focus_en": "Explain the experience, possible psychological mechanisms, and everyday relevance.",
            "focus_my": "အတွေ့အကြုံ၊ ဖြစ်နိုင်သော စိတ်ပညာဆိုင်ရာ လုပ်ငန်းစဉ်များနှင့် နေ့စဉ်ဘဝဆက်စပ်မှုကို ရှင်းပြပါ။",
            "outline_en": ["A relatable opening moment", "Define the central concept", "Explain evidence-supported mechanisms", "Explore everyday examples", "Balanced conclusion and reflection"],
            "outline_my": ["ရင်းနှီးလွယ်သော အဖွင့်အခန်း", "အဓိကအယူအဆကို အဓိပ္ပာယ်ဖွင့်ခြင်း", "အထောက်အထားရှိသော စိတ်ပညာလုပ်ငန်းစဉ်များ", "နေ့စဉ်ဘဝဥပမာများ", "မျှတသော နိဂုံးနှင့် ပြန်လည်စဉ်းစားရန်အချက်"],
            "checks_en": ["Define the key term using a credible source.", "Check claims against research or trusted institutions.", "Do not imply the same explanation applies to everyone."],
            "checks_my": ["ယုံကြည်စိတ်ချရသော ရင်းမြစ်ဖြင့် အဓိကဝေါဟာရကို ဖွင့်ဆိုပါ။", "အဆိုများကို သုတေသန သို့မဟုတ် ယုံကြည်ရသော အဖွဲ့အစည်းများဖြင့် စစ်ဆေးပါ။", "လူတိုင်းအတွက် ရှင်းလင်းချက်တစ်မျိုးတည်းသာ သက်ဆိုင်သည်ဟု မဆိုပါနှင့်။"],
        },
        {
            "title_en": f"Common Myths and Facts About {t}",
            "title_my": f"{t} နှင့်ပတ်သက်သော အထင်မှားမှုများနှင့် အမှန်တရားများ",
            "hook_en": f"Some popular beliefs about {t} sound convincing—but what does the evidence say?",
            "hook_my": f"{t} အကြောင်း လူကြားများတဲ့ အယူအဆတချို့က ယုံကြည်စရာကောင်းပါတယ်။ သက်သေအထောက်အထားက ဘာပြောသလဲ။",
            "focus_en": "Compare common assumptions with credible evidence and explain limitations.",
            "focus_my": "လူအများယုံကြည်သော အယူအဆများကို ယုံကြည်စိတ်ချရသော အထောက်အထားများနှင့် နှိုင်းယှဉ်ပြီး ကန့်သတ်ချက်များကို ရှင်းပြပါ။",
            "outline_en": ["Present a common belief", "Why it seems plausible", "What sources actually show", "Exceptions and limitations", "What viewers should remember"],
            "outline_my": ["လူကြားများသော အယူအဆကို တင်ပြခြင်း", "ယုံကြည်စရာကောင်းသည့် အကြောင်းရင်း", "ရင်းမြစ်များက အမှန်တကယ်ဖော်ပြသည့်အချက်", "ခြွင်းချက်နှင့် ကန့်သတ်ချက်များ", "ကြည့်ရှုသူများ မှတ်သားသင့်သည့်အချက်"],
            "checks_en": ["Do not call a claim a myth before checking it.", "Use multiple sources for disputed claims.", "Include study limitations and publication dates."],
            "checks_my": ["မစစ်ဆေးရသေးသော အဆိုကို အထင်မှားမှုဟု မသတ်မှတ်ပါနှင့်။", "အငြင်းပွားဖွယ်အဆိုများအတွက် ရင်းမြစ်အများအပြား အသုံးပြုပါ။", "သုတေသနကန့်သတ်ချက်နှင့် ထုတ်ဝေသည့်ရက်စွဲ ထည့်ပါ။"],
        },
        {
            "title_en": f"How {t} Shapes Everyday Choices",
            "title_my": f"{t} က နေ့စဉ်ဆုံးဖြတ်ချက်များကို ဘယ်လိုပုံဖော်သလဲ",
            "hook_en": "Could an unseen mental process be influencing an ordinary choice you make today?",
            "hook_my": "သတိမထားမိတဲ့ စိတ်ပိုင်းဆိုင်ရာ လုပ်ငန်းစဉ်တစ်ခုက ဒီနေ့ သင့်ရဲ့သာမန်ဆုံးဖြတ်ချက်ကို လွှမ်းမိုးနေနိုင်သလား။",
            "focus_en": "Connect psychological concepts to realistic decisions and behavior patterns.",
            "focus_my": "စိတ်ပညာအယူအဆများကို လက်တွေ့ဆုံးဖြတ်ချက်များနှင့် အပြုအမူပုံစံများနှင့် ချိတ်ဆက်ပါ။",
            "outline_en": ["Everyday scenario", "The decision process", "Relevant concepts", "A balanced real-world example", "Practical reflection"],
            "outline_my": ["နေ့စဉ်ဘဝအခြေအနေ", "ဆုံးဖြတ်ချက်ချသည့် လုပ်ငန်းစဉ်", "သက်ဆိုင်ရာ စိတ်ပညာအယူအဆများ", "မျှတသော လက်တွေ့ဥပမာ", "လက်တွေ့ပြန်လည်စဉ်းစားရန်အချက်"],
            "checks_en": ["Separate correlation from causation.", "Check whether findings generalize.", "Avoid diagnosing viewers."],
            "checks_my": ["ဆက်စပ်မှုနှင့် အကြောင်းရင်းဖြစ်မှုကို ခွဲခြားပါ။", "သုတေသနရလဒ်များကို အခြားအုပ်စုများတွင်လည်း အသုံးချနိုင်မှု စစ်ဆေးပါ။", "ကြည့်ရှုသူများကို ရောဂါသတ်မှတ်ခြင်း မပြုပါနှင့်။"],
        },
        {
            "title_en": f"What Science Knows—and Does Not Know—About {t}",
            "title_my": f"{t} အကြောင်း သိပ္ပံပညာ သိရှိထားသည့်အရာများနှင့် မသိရှိသေးသည့်အရာများ",
            "hook_en": f"What can research confidently tell us about {t}, and where does uncertainty remain?",
            "hook_my": f"{t} အကြောင်း သုတေသနတွေက ဘယ်အချက်တွေကို ယုံကြည်စိတ်ချစွာ ပြောနိုင်ပြီး ဘယ်နေရာတွေမှာ မသေချာသေးတာလဲ။",
            "focus_en": "Explain evidence quality, competing explanations, and unanswered questions.",
            "focus_my": "အထောက်အထားအရည်အသွေး၊ အခြားဖြစ်နိုင်သော ရှင်းလင်းချက်များနှင့် အဖြေမရသေးသော မေးခွန်းများကို ရှင်းပြပါ။",
            "outline_en": ["Central question", "Background and definitions", "What credible studies suggest", "Limitations and debate", "Open questions"],
            "outline_my": ["အဓိကမေးခွန်း", "နောက်ခံနှင့် အဓိပ္ပာယ်ဖွင့်ဆိုချက်များ", "ယုံကြည်ရသော သုတေသနများက ညွှန်ပြသည့်အချက်", "ကန့်သတ်ချက်နှင့် ဆွေးနွေးငြင်းခုံမှု", "အဖြေမရသေးသော မေးခွန်းများ"],
            "checks_en": ["Prefer reviews and reputable institutions.", "Check dates and corrections.", "Report uncertainty without overstating findings."],
            "checks_my": ["သုံးသပ်ချက်စာတမ်းများနှင့် ယုံကြည်ရသော အဖွဲ့အစည်းများကို ဦးစားပေးပါ။", "ရက်စွဲနှင့် ပြင်ဆင်ချက်များကို စစ်ဆေးပါ။", "ရလဒ်ကို ချဲ့ကားမပြောဘဲ မသေချာမှုကို ဖော်ပြပါ။"],
        },
        {
            "title_en": f"A Human Story Exploring {t}",
            "title_my": f"{t} ကို လူ့ဘဝဇာတ်လမ်းတစ်ခုမှတစ်ဆင့် လေ့လာခြင်း",
            "hook_en": f"Imagine a person facing {t}. What might they experience, and what can evidence help us understand?",
            "hook_my": f"{t} ကို ရင်ဆိုင်နေရသူတစ်ဦးကို စိတ်ကူးကြည့်ပါ။ သူ ဘာတွေကြုံတွေ့နိုင်ပြီး အထောက်အထားတွေက ဘာကို နားလည်စေနိုင်သလဲ။",
            "focus_en": "Use a clearly labeled fictional scenario to humanize evidence without inventing a real case.",
            "focus_my": "ဖြစ်ရပ်မှန်ဟု မဟန်ဆောင်ဘဲ အထောက်အထားများကို လူ့ဘဝနှင့် ချိတ်ဆက်ရန် စိတ်ကူးယဉ်ဇာတ်လမ်းကို အသုံးပြုပါ။",
            "outline_en": ["Introduce a fictional person", "Show the challenge", "Connect to established concepts", "Explore supportive responses", "Empathetic takeaway"],
            "outline_my": ["စိတ်ကူးယဉ်ဇာတ်ကောင်ကို မိတ်ဆက်ခြင်း", "အခက်အခဲကို ဖော်ပြခြင်း", "အတည်ပြုထားသော အယူအဆများနှင့် ချိတ်ဆက်ခြင်း", "အထောက်အကူဖြစ်နိုင်သော တုံ့ပြန်မှုများ", "စာနာမှုပါသော နိဂုံး"],
            "checks_en": ["Label fictional/composite scenes clearly.", "Never invent researcher quotations.", "Cite factual psychological claims."],
            "checks_my": ["စိတ်ကူးယဉ်ဇာတ်ဝင်ခန်းဖြစ်ကြောင်း ရှင်းလင်းဖော်ပြပါ။", "သုတေသီများ၏ ကိုးကားစကားကို မတီထွင်ပါနှင့်။", "စိတ်ပညာဆိုင်ရာ အချက်အလက်များအတွက် ရင်းမြစ်ဖော်ပြပါ။"],
        },
    ]
    return templates

def word_chunks(text, max_words=24):
    words = re.findall(r"\S+", text.strip())
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]

def build_scenes(script, max_words=22):
    chunks = word_chunks(script, max_words)
    scenes = []
    for i, chunk in enumerate(chunks, start=1):
        scenes.append({
            "scene": i,
            "duration": 9,
            "narration": chunk,
            "visual": "Cinematic documentary B-roll illustrating the narration; use a realistic, respectful, evidence-led visual.",
            "camera": "Slow push-in or gentle tracking shot; avoid distracting movement.",
            "on_screen_text": "",
            "sfx": "",
            "transition": "Soft cut",
        })
    return scenes

def to_srt(text, seconds_per_line=5):
    lines = [x.strip() for x in re.split(r"(?<=[.!?။])\s+|\n+", text.strip()) if x.strip()]
    if not lines:
        lines = [text.strip()] if text.strip() else []
    output = []
    current = 0
    for i, line in enumerate(lines, start=1):
        start = current
        end = current + seconds_per_line
        def stamp(sec):
            h = sec // 3600
            m = (sec % 3600) // 60
            s = sec % 60
            return f"{h:02}:{m:02}:{s:02},000"
        output.extend([str(i), f"{stamp(start)} --> {stamp(end)}", line, ""])
        current = end
    return "\n".join(output)

def project_export(data):
    return json.dumps(data, ensure_ascii=False, indent=2)

# Sidebar and authentication
with st.sidebar:
    st.title("🧠 Studio V3")
    st.caption("Hybrid Documentary • Standard Research • Step-by-step")
auth_panel()

if st.session_state.supabase and st.session_state.user:
    refresh_projects()

project = st.session_state.active_project
st.title("🧠 Psychology Documentary AI Studio")
st.caption("Version 3.0 • Hybrid Cinematic + Educational • Standard Research • Step-by-step Workflow")

# Project settings
with st.container(border=True):
    st.subheader("1. Project Setup / Project စတင်သတ်မှတ်ခြင်း")
    topic_col, title_col = st.columns(2)
    with topic_col:
        project["topic"] = st.text_input("Documentary topic / အကြောင်းအရာ", value=project.get("topic", ""), placeholder="e.g. Why do people overthink?")
    with title_col:
        project["title"] = st.text_input("Project title / Project ခေါင်းစဉ်", value=project.get("title", ""))
    a, b, c = st.columns(3)
    with a:
        project["content_language"] = st.selectbox("Content language / အကြောင်းအရာဘာသာစကား", ["English", "Burmese", "English + Burmese"], index=["English", "Burmese", "English + Burmese"].index(project.get("content_language", "English + Burmese")))
    with b:
        project["voice_language"] = st.selectbox("Voice language / အသံဘာသာစကား", ["English", "Burmese", "English + Burmese"], index=["English", "Burmese", "English + Burmese"].index(project.get("voice_language", "English + Burmese")))
    with c:
        project["research_mode"] = st.selectbox("Research mode", ["Standard"], index=0)
    project["documentary_style"] = "Hybrid (Cinematic + Educational)"
    project["workflow_mode"] = "Step-by-step"
    st.caption("Style: Hybrid (Cinematic + Educational) | Workflow: Idea → Research → Script → Scene → Voice → Media → Final Review")

save_col, new_col, export_col = st.columns(3)
with save_col:
    if st.button("💾 Save Project / သိမ်းမည်", type="primary", use_container_width=True):
        save_project()
with new_col:
    if st.button("＋ New Project / အသစ်စမည်", use_container_width=True):
        st.session_state.active_project = DEFAULT_DATA.copy()
        st.session_state.active_project_id = None
        st.rerun()
with export_col:
    st.download_button("⬇️ Export Project JSON", project_export(project), file_name="psychology_documentary_project.json", mime="application/json", use_container_width=True)

# Library
with st.expander("📚 Project Library / သိမ်းထားသော Project များ", expanded=False):
    if db_ready():
        if st.button("Refresh Library"):
            refresh_projects()
        if not st.session_state.project_list:
            st.info("သိမ်းထားသော Project မရှိသေးပါ။")
        for row in st.session_state.project_list:
            c1, c2, c3, c4 = st.columns([4, 1, 1, 1])
            with c1:
                st.write(f"**{row.get('title') or row.get('topic') or 'Untitled'}**")
                st.caption(f"{row.get('topic','')} • {row.get('updated_at','')}")
            with c2:
                if st.button("Open", key=f"open_{row['id']}"):
                    load_project(row)
            with c3:
                if st.button("☆", key=f"fav_{row['id']}"):
                    d = clean_project(row.get("data", {}))
                    d["favorite"] = not d.get("favorite", False)
                    st.session_state.supabase.table("projects").update({"data": d, "updated_at": now_iso()}).eq("id", row["id"]).execute()
                    refresh_projects()
            with c4:
                if st.button("Delete", key=f"del_{row['id']}"):
                    delete_project(row["id"])
    else:
        st.info("Cloud Library အသုံးပြုရန် Supabase account ဖြင့် Sign in ဝင်ပါ။ Sign in မဝင်သေးလျှင် လက်ရှိ browser session အတွင်းသာ စမ်းသပ်နိုင်ပါသည်။")

st.divider()
tabs = st.tabs([
    "💡 Idea",
    "🔎 Research",
    "✍️ Script",
    "🎬 Scenes",
    "🎙️ Voice",
    "🖼️ Media",
    "✅ Quality Control",
    "🚀 YouTube",
    "📦 Export",
])

# IDEA
with tabs[0]:
    st.subheader("Idea Finder")
    st.write("Topic အပေါ်မူတည်၍ Documentary idea များကို စီစဉ်ပေးသည်။ လက်ရှိအဆင့်သည် template-based ဖြစ်ပြီး Live AI model မချိတ်ဆက်ရသေးပါ။")
    if st.button("Generate 5 Ideas / Idea ၅ ခုဖန်တီးမည်", type="primary", disabled=not project["topic"].strip()):
        project["ideas"] = make_ideas(project["topic"], project["content_language"])
    for idx, idea in enumerate(project.get("ideas", [])):
        title = idea["title_en"] if project["content_language"] == "English" else idea["title_my"] if project["content_language"] == "Burmese" else idea["title_en"] + " / " + idea["title_my"]
        with st.expander(f"Idea {idx+1}: {title}", expanded=(idx == 0)):
            if project["content_language"] in ("English", "English + Burmese"):
                st.markdown("**Hook**")
                st.write(idea["hook_en"])
                st.markdown("**Focus**")
                st.write(idea["focus_en"])
                st.markdown("**Structure**")
                st.markdown("\n".join(f"- {x}" for x in idea["outline_en"]))
            if project["content_language"] in ("Burmese", "English + Burmese"):
                st.markdown("**အဖွင့် Hook**")
                st.write(idea["hook_my"])
                st.markdown("**အဓိကအကြောင်းအရာ**")
                st.write(idea["focus_my"])
                st.markdown("**ဇာတ်လမ်းဖွဲ့စည်းပုံ**")
                st.markdown("\n".join(f"- {x}" for x in idea["outline_my"]))
            if st.button("Use this idea / ဒီ Idea ကိုရွေးမည်", key=f"useidea_{idx}"):
                project["selected_idea"] = idx
                project["title"] = idea["title_en"] if project["content_language"] == "English" else idea["title_my"] if project["content_language"] == "Burmese" else idea["title_en"] + " / " + idea["title_my"]
                st.success("Idea ရွေးချယ်ပြီးပါပြီ။")
                st.rerun()

# RESEARCH
with tabs[1]:
    st.subheader("Standard Research Desk")
    st.info("ဒီအပိုင်းသည် အခမဲ့အသုံးပြုနိုင်သော Research စီမံခန့်ခွဲမှုဖြစ်သည်။ အလိုအလျောက် Web Research/Fact-check မလုပ်ပါ။ ရင်းမြစ်များကို ကိုယ်တိုင်ထည့်သွင်းပြီး စစ်ဆေးပါ။")
    q = project.get("topic", "")
    if q:
        search_q = quote_plus(q + " psychology research")
        st.markdown(f"- [Google Scholar မှ ရှာရန်](https://scholar.google.com/scholar?q={search_q})")
        st.markdown(f"- [PubMed မှ ရှာရန်](https://pubmed.ncbi.nlm.nih.gov/?term={search_q})")
        st.markdown(f"- [Google Search မှ ရှာရန်](https://www.google.com/search?q={search_q})")
    with st.form("source_form", clear_on_submit=True):
        st.markdown("**Add a source / ရင်းမြစ်ထည့်ရန်**")
        source_title = st.text_input("Source title / ရင်းမြစ်ခေါင်းစဉ်")
        source_url = st.text_input("Source URL")
        source_author = st.text_input("Author / Organization")
        source_date = st.text_input("Publication date (if known)")
        source_note = st.text_area("Key finding and notes / အဓိကတွေ့ရှိချက်")
        source_type = st.selectbox("Source type", ["Peer-reviewed study", "Systematic review", "University", "Government / Public health", "Trusted organization", "News / Other"])
        if st.form_submit_button("Add source"):
            if source_title.strip() and source_url.strip():
                project.setdefault("research_sources", []).append({
                    "title": source_title.strip(), "url": source_url.strip(),
                    "author": source_author.strip(), "date": source_date.strip(),
                    "note": source_note.strip(), "type": source_type,
                })
                st.success("Source added.")
            else:
                st.warning("Source title နှင့် URL ဖြည့်ပါ။")
    for i, src in enumerate(project.get("research_sources", [])):
        with st.expander(f"{i+1}. {src.get('title','Untitled source')}"):
            st.write(f"**Type:** {src.get('type','')}")
            st.write(f"**Author/Organization:** {src.get('author','')}")
            st.write(f"**Date:** {src.get('date','')}")
            st.write(src.get("note",""))
            st.markdown(f"[Open source]({src.get('url','#')})")
            if st.button("Remove source", key=f"rmsrc_{i}"):
                project["research_sources"].pop(i)
                st.rerun()
    st.markdown("#### Claim verification / အဆိုအချက် စစ်ဆေးခြင်း")
    with st.form("claim_form", clear_on_submit=True):
        claim = st.text_area("Factual claim to verify / စစ်ဆေးရမည့် အချက်")
        evidence = st.text_area("Evidence and source / အထောက်အထား")
        status = st.selectbox("Verification status", ["Not checked", "Supported", "Partially supported", "Conflicting evidence", "Unsupported"])
        if st.form_submit_button("Add claim"):
            if claim.strip():
                project.setdefault("claims", []).append({"claim": claim.strip(), "evidence": evidence.strip(), "status": status})
    for i, item in enumerate(project.get("claims", [])):
        st.write(f"**{item['status']}** — {item['claim']}")
        if item.get("evidence"):
            st.caption(item["evidence"])

# SCRIPT
with tabs[2]:
    st.subheader("Documentary Script Writer")
    st.caption("အောက်ပါ Draft Builder သည် ဖွဲ့စည်းပုံအတွက် အကူအညီဖြစ်သည်။ AI အလိုအလျောက်ရေးသားမှု မဟုတ်ပါ။")
    if project.get("selected_idea") is not None and project.get("ideas"):
        chosen = project["ideas"][project["selected_idea"]]
        if project["content_language"] == "English":
            default_script = "\n\n".join([chosen["hook_en"], chosen["focus_en"], *chosen["outline_en"]])
        elif project["content_language"] == "Burmese":
            default_script = "\n\n".join([chosen["hook_my"], chosen["focus_my"], *chosen["outline_my"]])
        else:
            default_script = "\n\n".join([chosen["hook_en"], chosen["hook_my"], chosen["focus_en"], chosen["focus_my"], "ENGLISH OUTLINE:\n" + "\n".join(chosen["outline_en"]), "မြန်မာအစီအစဉ်:\n" + "\n".join(chosen["outline_my"])])
    else:
        default_script = project.get("script", "")
    project["script"] = st.text_area("Script / ဇာတ်ညွှန်း", value=project.get("script") or default_script, height=360, placeholder="Write or paste your documentary narration here...")
    wc = len(re.findall(r"\S+", project["script"]))
    st.caption(f"Approximate word count: {wc}")
    st.text_area("Story structure checklist", value="1. Strong hook\n2. Context and central question\n3. Evidence-led explanation\n4. Real-life examples\n5. Limitations and balanced analysis\n6. Memorable conclusion", height=150, disabled=True)

# SCENES
with tabs[3]:
    st.subheader("Scene Builder")
    st.write("Narration ကို စာလုံးအရေအတွက်အလိုက် Scene ခွဲပေးသည်။ Scene ကြာချိန်သည် ခန့်မှန်းချက်ဖြစ်ပြီး အသံဖတ်နှုန်းဖြင့် ပြန်စစ်ပါ။")
    max_words = st.slider("Approx. words per scene", 12, 45, 22)
    if st.button("Split script into scenes / Scene ခွဲမည်", disabled=not project.get("script","").strip()):
        project["scenes"] = build_scenes(project["script"], max_words)
    scenes = project.get("scenes", [])
    if scenes:
        st.caption(f"{len(scenes)} scenes • estimated {sum(s.get('duration',9) for s in scenes)} seconds")
        for i, scene in enumerate(scenes):
            with st.expander(f"Scene {scene['scene']} — {scene.get('duration',9)} sec", expanded=(i == 0)):
                scene["narration"] = st.text_area("Narration", scene["narration"], key=f"narr_{i}")
                scene["duration"] = st.number_input("Duration (seconds)", min_value=1, max_value=120, value=int(scene.get("duration",9)), key=f"dur_{i}")
                scene["visual"] = st.text_area("Visual direction / Image or video prompt", scene["visual"], key=f"vis_{i}")
                scene["camera"] = st.text_input("Camera direction", scene["camera"], key=f"cam_{i}")
                scene["on_screen_text"] = st.text_input("On-screen text", scene.get("on_screen_text",""), key=f"ost_{i}")
                scene["sfx"] = st.text_input("Sound effects", scene.get("sfx",""), key=f"sfx_{i}")
                scene["transition"] = st.text_input("Transition", scene.get("transition","Soft cut"), key=f"trans_{i}")
                if st.button("Regenerate visual direction", key=f"regen_{i}"):
                    scene["visual"] = "Create a cinematic, realistic documentary visual that directly illustrates: " + scene["narration"]
                    st.rerun()
        if st.button("Update scene numbers"):
            for i, scene in enumerate(scenes, 1):
                scene["scene"] = i
            st.success("Scene numbers updated.")

# VOICE
with tabs[4]:
    st.subheader("Voice & Audio Production")
    st.info("Voice direction နှင့် recording notes ကို စီစဉ်နိုင်သည်။ လက်ရှိ App တွင် အသံဖိုင်ထုတ်ပေးသော TTS Engine မချိတ်ဆက်ရသေးပါ။")
    project["voice_notes"] = st.text_area(
        "Narration and audio direction",
        value=project.get("voice_notes",""),
        height=220,
        placeholder="Tone: calm, clear, thoughtful. Pace: natural. Emotion: curious but not sensational. BGM: subtle cinematic ambient. SFX: minimal and purposeful.",
    )
    st.markdown("**Suggested free workflow**")
    st.write("- Record your own narration, or use a free TTS service after checking its commercial-use terms.")
    st.write("- Keep background music lower than narration.")
    st.write("- Confirm the voice supports your chosen language and pronunciation.")
    st.write("- Save proof of licenses for music and sound effects.")

# MEDIA
with tabs[5]:
    st.subheader("Stock Media & Visual Planning")
    st.info("Media search links are provided; the App does not download media or automatically verify licenses.")
    topic_q = quote_plus(project.get("topic","documentary"))
    st.markdown(f"- [Pexels video search](https://www.pexels.com/search/videos/{topic_q}/)")
    st.markdown(f"- [Pixabay video search](https://pixabay.com/videos/search/{topic_q}/)")
    st.markdown(f"- [Wikimedia Commons search](https://commons.wikimedia.org/w/index.php?search={topic_q})")
    project["media_plan"] = st.text_area(
        "Media plan / Visual asset notes",
        value=project.get("media_plan",""),
        height=260,
        placeholder="Scene 1: ...\nAsset URL: ...\nCreator: ...\nLicense: ...\nAttribution required: Yes/No",
    )
    st.caption("အသုံးမပြုမီ media တစ်ခုချင်းစီ၏ license၊ attribution၊ commercial-use ခွင့်ပြုချက်ကို စစ်ဆေးပါ။")

# QUALITY CONTROL
with tabs[6]:
    st.subheader("Final Quality Control")
    checks = [
        "Key factual claims have credible sources.",
        "Source author/organization and publication date are recorded where available.",
        "Evidence is separated from opinion or interpretation.",
        "Uncertainty and study limitations are clearly stated.",
        "No invented quotations, statistics, or real-life cases.",
        "Script has a clear beginning, middle, and ending.",
        "No unnecessary repetition or filler.",
        "Scene narration fits the planned duration when read aloud.",
        "Visuals accurately represent the narration.",
        "Spelling, grammar, names, and subtitles have been reviewed.",
        "Media and music licenses have been checked.",
        "The presentation adds original explanation and analysis.",
        "YouTube title, thumbnail, and description are not misleading.",
    ]
    old_qc = project.get("qc", {})
    for i, item in enumerate(checks):
        old_qc[item] = st.checkbox(item, value=bool(old_qc.get(item, False)), key=f"qc_{i}")
    project["qc"] = old_qc
    completed = sum(1 for x in checks if old_qc.get(x))
    st.progress(completed / len(checks))
    st.write(f"Completed: {completed}/{len(checks)}")
    if completed == len(checks):
        st.success("All checklist items marked complete. This is a self-review checklist, not an independent fact-check.")

# YOUTUBE
with tabs[7]:
    st.subheader("YouTube Publishing Assistant")
    pub = project.get("publishing", {})
    pub["title"] = st.text_input("SEO title", value=pub.get("title", project.get("title","")))
    pub["thumbnail_prompt"] = st.text_area("Thumbnail image prompt", value=pub.get("thumbnail_prompt","Cinematic psychology documentary thumbnail, one clear central visual metaphor, strong contrast, clean composition, space for short title text, no logos."), height=100)
    pub["description"] = st.text_area("Description", value=pub.get("description",""), height=160)
    pub["tags"] = st.text_input("Tags (comma-separated)", value=pub.get("tags","psychology, documentary, human behavior"))
    pub["chapters"] = st.text_area("Chapters / timestamps", value=pub.get("chapters","00:00 Introduction\n00:30 The central question\n02:00 Evidence and explanation\n06:00 Real-life implications\n08:30 Conclusion"), height=120)
    pub["pinned_comment"] = st.text_area("Pinned comment", value=pub.get("pinned_comment","What part of this topic surprised you most? Share your thoughts respectfully below."))
    st.caption("These are editable publishing templates. Check every title, claim, and timestamp against the finished video.")
    project["publishing"] = pub

# EXPORT
with tabs[8]:
    st.subheader("Export Center")
    st.write("Export the current project and production materials.")
    script_text = project.get("script","")
    srt_en = to_srt(script_text)
    srt_my = to_srt(script_text)
    project["subtitles_en"] = project.get("subtitles_en") or srt_en
    project["subtitles_my"] = project.get("subtitles_my") or srt_my
    e1, e2 = st.columns(2)
    with e1:
        st.download_button("Download Project JSON", project_export(project), "project_v3.json", "application/json", use_container_width=True)
        st.download_button("Download Script TXT", script_text, "documentary_script.txt", "text/plain", use_container_width=True)
        st.download_button("Download English SRT draft", project["subtitles_en"], "subtitles_en.srt", "text/plain", use_container_width=True)
    with e2:
        st.download_button("Download Burmese SRT draft", project["subtitles_my"], "subtitles_burmese.srt", "text/plain", use_container_width=True)
        scenes_text = json.dumps(project.get("scenes", []), ensure_ascii=False, indent=2)
        st.download_button("Download Scene Plan JSON", scenes_text, "scene_plan.json", "application/json", use_container_width=True)
        sources_text = json.dumps(project.get("research_sources", []), ensure_ascii=False, indent=2)
        st.download_button("Download Sources JSON", sources_text, "research_sources.json", "application/json", use_container_width=True)
    bundle = io.BytesIO()
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project_v3.json", project_export(project))
        zf.writestr("documentary_script.txt", script_text)
        zf.writestr("subtitles_en.srt", project["subtitles_en"])
        zf.writestr("subtitles_burmese.srt", project["subtitles_my"])
        zf.writestr("scene_plan.json", scenes_text)
        zf.writestr("research_sources.json", sources_text)
        zf.writestr("publishing_package.json", json.dumps(project.get("publishing",{}), ensure_ascii=False, indent=2))
    st.download_button("📦 Download Complete Project ZIP", bundle.getvalue(), "psychology_documentary_studio_v3.zip", "application/zip", type="primary", use_container_width=True)

st.divider()
st.caption(
    "Version 3.0 — Standard Research workspace. Supabase Cloud Library requires the projects table and Row Level Security policies. "
    "AI model generation, automatic live research, fact-checking, and TTS audio are not connected in this build."
)

with st.expander("Supabase database setup (one-time)"):
    st.markdown(""" Run this SQL in Supabase → SQL Editor. It creates a private per-user project table. ```sql create table if not exists public.projects ( id uuid primary key default gen_random_uuid(), user_id uuid not null references auth.users(id) on delete cascade, title text, topic text, content_language text, voice_language text, data jsonb not null default '{}'::jsonb, created_at timestamptz not null default now(), updated_at timestamptz not null default now() ); alter table public.projects enable row level security; create policy "Users can read own projects" on public.projects for select to authenticated using (auth.uid() = user_id); create policy "Users can insert own projects" on public.projects for insert to authenticated with check (auth.uid() = user_id); create policy "Users can update own projects" on public.projects for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id); create policy "Users can delete own projects" on public.projects for delete to authenticated using (auth.uid() = user_id); ``` Keep `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in Streamlit Cloud → App settings → Secrets. Never put a Supabase secret/service-role key in this app or in GitHub. """)

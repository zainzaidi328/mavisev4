import streamlit as st
import requests
import base64
import os
import uuid
from db import create_user, verify_user, save_video_record, get_user_videos, get_user_stats, get_user_video_timeline, get_recent_videos
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import time

st.set_page_config(page_title="MAVISE", page_icon="◼", layout="wide")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = None

CSS = """
<link rel="preconnect" href="https://api.fontshare.com">
<link href="https://api.fontshare.com/v2/css?f[]=clash-display@700,600&f[]=satoshi@400,500,700&display=swap" rel="stylesheet">
<style>
:root{--bg:#f2f2f2;--ink:#111111;--gray1:#838282;--gray2:#b6b5b5;--border:rgba(30,30,30,0.10);--dark:#1e1e1e;--emerald:#34D399;--echo1:#bfbfbf;--echo2:#c9c9c9;--echo3:#d1d1d1;--echo4:#d9d9d9;}
html,body,[class*="css"]{font-family:'Satoshi',sans-serif!important;background:var(--bg)!important;}
.stApp{background:var(--bg)!important;}
h1,h2,h3,h4,h5,h6{font-family:'Clash Display',sans-serif!important;color:var(--ink)!important;letter-spacing:-0.03em;}
p,span,div,label{color:var(--ink);}

/* ── NAV ── */
header[data-testid="stHeader"]{background:rgba(242,242,242,0.92)!important;backdrop-filter:blur(12px);border-bottom:1px solid var(--border);}

/* ── ECHO STACK ── */
.echo-wrap{position:relative;display:inline-block;line-height:0.9;}
.echo-layer{position:absolute;top:0;left:0;pointer-events:none;font-family:'Clash Display',sans-serif;font-weight:700;letter-spacing:-0.05em;line-height:0.9;}
.el1{color:var(--echo1);transform:translate(-0.04em,-0.04em);}
.el2{color:var(--echo2);transform:translate(-0.08em,-0.08em);}
.el3{color:var(--echo3);transform:translate(-0.12em,-0.12em);}
.el4{color:var(--echo4);transform:translate(-0.16em,-0.16em);}
.echo-front{position:relative;color:var(--ink);font-family:'Clash Display',sans-serif;font-weight:700;letter-spacing:-0.05em;line-height:0.9;}

/* ── CARDS ── */
.mv-card{background:#fff;border:1px solid var(--border);border-radius:4px;padding:2rem;margin-bottom:1.5rem;transition:box-shadow .3s ease,transform .3s ease;}
.mv-card:hover{box-shadow:0 12px 40px rgba(17,17,17,0.08);transform:translateY(-2px);}
.mv-card-dark{background:var(--dark);border:1px solid rgba(255,255,255,0.06);border-radius:4px;padding:2rem;margin-bottom:1.5rem;}

/* ── STAT CARDS ── */
.stat-num{font-family:'Clash Display',sans-serif;font-size:3rem;font-weight:700;color:var(--emerald);letter-spacing:-0.04em;line-height:1;}
.stat-label{font-family:'Satoshi',sans-serif;font-size:0.75rem;font-weight:700;letter-spacing:0.15em;text-transform:uppercase;color:var(--gray2);margin-top:0.4rem;}

/* ── PILL BUTTON ── */
.stButton>button{background:#fff!important;color:var(--ink)!important;font-family:'Satoshi',sans-serif!important;font-weight:700!important;font-size:0.8rem!important;letter-spacing:0.08em!important;text-transform:uppercase!important;border:1px solid var(--dark)!important;border-radius:9999px!important;padding:0.55rem 1.6rem!important;transition:all .25s ease!important;}
.stButton>button:hover{background:var(--ink)!important;color:#f2f2f2!important;transform:scale(1.04)!important;}
.stButton>button[kind="primary"]{background:var(--ink)!important;color:#f2f2f2!important;}
.stButton>button[kind="primary"]:hover{background:var(--dark)!important;}

/* ── INPUTS ── */
.stTextInput>div>div>input{background:#fff!important;color:var(--ink)!important;border:1px solid var(--border)!important;border-radius:4px!important;font-family:'Satoshi',sans-serif!important;}
.stTextInput>div>div>input:focus{border-color:var(--ink)!important;box-shadow:none!important;}

/* ── DIVIDER ── */
.mv-hr{border:none;border-top:1px solid var(--border);margin:1.5rem 0;}

/* ── NAV LINK STYLE ── */
.nav-brand{font-family:'Clash Display',sans-serif;font-weight:700;font-size:1.4rem;letter-spacing:-0.04em;color:var(--ink);}
.nav-user{font-family:'Satoshi',sans-serif;font-size:0.8rem;font-weight:500;color:var(--gray1);text-align:right;padding-top:0.75rem;}

/* ── SECTION LABELS ── */
.section-label{font-family:'Satoshi',sans-serif;font-size:0.7rem;font-weight:700;letter-spacing:0.2em;text-transform:uppercase;color:var(--gray2);margin-bottom:0.75rem;}
.section-title{font-family:'Clash Display',sans-serif;font-size:2.8rem;font-weight:700;letter-spacing:-0.04em;line-height:0.95;color:var(--ink);margin-bottom:0.5rem;}

/* ── RECENT ACTIVITY ITEM ── */
.act-item{border-left:2px solid var(--ink);padding:0.6rem 0.8rem;margin-bottom:0.6rem;background:#fafafa;}

/* ── FILE UPLOADER ── */
[data-testid="stFileUploaderDropzone"]{border:1px dashed var(--border)!important;border-radius:4px!important;background:#fafafa!important;}

/* ── FADE IN ── */
@keyframes fadeUp{from{opacity:0;transform:translateY(20px);}to{opacity:1;transform:translateY(0);}}
.fade-up{animation:fadeUp 0.7s cubic-bezier(0.16,1,0.3,1) forwards;}

/* hide streamlit chrome */
#MainMenu,footer,[data-testid="stToolbar"]{visibility:hidden;}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

SAVED_VIDEOS_DIR = "saved_videos"
os.makedirs(SAVED_VIDEOS_DIR, exist_ok=True)

if "current_nav" not in st.session_state:
    st.session_state.current_nav = "Analytics Dashboard"

def echo(word, size="6rem"):
    return f"""
    <div class="echo-wrap" style="font-size:{size};">
      <span class="echo-layer el4">{word}</span>
      <span class="echo-layer el3">{word}</span>
      <span class="echo-layer el2">{word}</span>
      <span class="echo-layer el1">{word}</span>
      <span class="echo-front">{word}</span>
    </div>"""

if st.session_state.logged_in:
    nav_cols = st.columns([2.5, 1, 1, 1.2, 0.7, 1])
    with nav_cols[0]:
        st.markdown("<div class='nav-brand'>◼ MAVISE</div>", unsafe_allow_html=True)
    with nav_cols[1]:
        if st.button("Dashboard", use_container_width=True,
                     type="primary" if st.session_state.current_nav == "Analytics Dashboard" else "secondary"):
            st.session_state.current_nav = "Analytics Dashboard"; st.rerun()
    with nav_cols[2]:
        if st.button("Studio", use_container_width=True,
                     type="primary" if st.session_state.current_nav == "Enhance Studio" else "secondary"):
            st.session_state.current_nav = "Enhance Studio"; st.rerun()
    with nav_cols[3]:
        if st.button("Saved Videos", use_container_width=True,
                     type="primary" if st.session_state.current_nav == "My Saved Videos" else "secondary"):
            st.session_state.current_nav = "My Saved Videos"; st.rerun()
    with nav_cols[4]:
        if st.button("Logout", use_container_width=True):
            st.session_state.current_nav = "Logout"; st.rerun()
    with nav_cols[5]:
        st.markdown(f"<div class='nav-user'>{st.session_state.username}</div>", unsafe_allow_html=True)
    st.markdown("<hr class='mv-hr'>", unsafe_allow_html=True)
    nav = st.session_state.current_nav
else:
    nav = "Login"

# ── ROUTING ──
if nav == "Logout":
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = None
    st.rerun()

elif nav == "Login":
    if "show_signup" not in st.session_state:
        st.session_state.show_signup = False

    st.markdown("<div style='padding:3rem 0 1rem;'>", unsafe_allow_html=True)
    st.markdown(echo("MAVISE", "8vw"), unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("<p class='section-label' style='margin-top:1.5rem;'>Multimodal Audio-Visual Speech Enhancement</p>", unsafe_allow_html=True)
    st.markdown("<p style='font-family:Satoshi,sans-serif;font-size:1.1rem;color:#838282;margin-bottom:2.5rem;'>Clarity, Reimagined.</p>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        st.markdown("<div class='mv-card'>", unsafe_allow_html=True)
        if not st.session_state.show_signup:
            st.markdown("<h3 style='margin-bottom:1.2rem;'>Sign In</h3>", unsafe_allow_html=True)
            l_user = st.text_input("Username", key="l_user")
            l_pass = st.text_input("Password", type="password", key="l_pass")
            if st.button("Log In", use_container_width=True, type="primary"):
                uid = verify_user(l_user, l_pass)
                if uid:
                    st.session_state.logged_in = True
                    st.session_state.user_id = uid
                    st.session_state.username = l_user
                    st.toast("Logged in successfully!", icon="✅")
                    st.rerun()
                else:
                    st.error("Invalid username or password")
            st.markdown("<hr class='mv-hr'>", unsafe_allow_html=True)
            if st.button("Create new account", use_container_width=True):
                st.session_state.show_signup = True; st.rerun()
        else:
            st.markdown("<h3 style='margin-bottom:1.2rem;'>Create Account</h3>", unsafe_allow_html=True)
            r_user = st.text_input("New Username", key="r_user")
            r_pass = st.text_input("New Password", type="password", key="r_pass")
            if st.button("Create Account", use_container_width=True, type="primary"):
                if r_user and r_pass:
                    if create_user(r_user, r_pass):
                        st.toast("Account created! You can now log in.", icon="🎉")
                        st.session_state.show_signup = False; st.rerun()
                    else:
                        st.error("Username already exists.")
                else:
                    st.error("Please provide both username and password.")
            st.markdown("<hr class='mv-hr'>", unsafe_allow_html=True)
            if st.button("Already have an account? Log In", use_container_width=True):
                st.session_state.show_signup = False; st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

elif nav == "Analytics Dashboard":
    st.markdown("<div class='section-label fade-up'>Overview</div>", unsafe_allow_html=True)
    st.markdown(echo("Dashboard", "4.5rem"), unsafe_allow_html=True)
    st.markdown("<p style='font-family:Satoshi;color:#838282;margin:1rem 0 2rem;font-size:1rem;'>Track your enhancement history and system metrics.</p>", unsafe_allow_html=True)

    total_videos = get_user_stats(st.session_state.user_id)
    timeline_data = get_user_video_timeline(st.session_state.user_id)
    recent_vids = get_recent_videos(st.session_state.user_id, limit=5)

    c1, c2, c3 = st.columns(3)
    for col, num, label in [
        (c1, str(total_videos), "Total Enhancements"),
        (c2, "v2.1", "Model Version"),
        (c3, "Online", "System Status"),
    ]:
        with col:
            color = "#34D399" if label == "System Status" else "#111111"
            st.markdown(f"""
            <div class='mv-card-dark'>
              <div class='stat-label'>{label}</div>
              <div class='stat-num' style='color:{color};'>{num}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<hr class='mv-hr'>", unsafe_allow_html=True)
    col_chart, col_recent = st.columns([2, 1], gap="large")
    with col_chart:
        st.markdown("<div class='section-label'>Enhancement Activity</div>", unsafe_allow_html=True)
        st.markdown("<div class='mv-card'>", unsafe_allow_html=True)
        if timeline_data:
            df = pd.DataFrame(timeline_data, columns=['Date', 'Videos Processed'])
            df['Date'] = pd.to_datetime(df['Date'])
            fig = px.area(df, x='Date', y='Videos Processed', color_discrete_sequence=['#111111'])
            fig.update_layout(
                plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#111111', family='Satoshi'),
                xaxis=dict(showgrid=False, title="Date", color='#838282'),
                yaxis=dict(showgrid=True, gridcolor='rgba(17,17,17,0.08)', title="Videos Enhanced", color='#838282'),
                margin=dict(l=10, r=10, t=10, b=10)
            )
            fig.update_traces(fillcolor='rgba(17,17,17,0.07)', line=dict(width=2))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No activity yet. Start enhancing in the Studio!")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_recent:
        st.markdown("<div class='section-label'>Recent Activity</div>", unsafe_allow_html=True)
        st.markdown("<div class='mv-card' style='min-height:260px;'>", unsafe_allow_html=True)
        if recent_vids:
            for fname, c_date, _ in recent_vids:
                short_fname = fname if len(fname) < 22 else fname[:19] + "…"
                date_str = c_date.split(" ")[0] if " " in c_date else c_date
                st.markdown(f"""
                <div class='act-item'>
                  <div style='font-weight:700;font-size:0.85rem;color:#111;'>{short_fname}</div>
                  <div style='font-size:0.75rem;color:#838282;'>{date_str}</div>
                </div>""", unsafe_allow_html=True)
        else:
            st.write("No recent videos.")
        st.markdown("</div>", unsafe_allow_html=True)

elif nav == "Enhance Studio":
    st.markdown("<div class='section-label fade-up'>AI Workspace</div>", unsafe_allow_html=True)
    st.markdown(echo("Studio", "4.5rem"), unsafe_allow_html=True)
    st.markdown("<p style='font-family:Satoshi;color:#838282;margin:1rem 0 2rem;font-size:1rem;'>Multimodal Audio-Visual Speech Enhancement — powered by lip-reading AI.</p>", unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")
    with col1:
        st.markdown("<div class='mv-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-label'>Inputs</div>", unsafe_allow_html=True)
        st.markdown("<h3 style='margin-bottom:0.5rem;'>Upload Media</h3>", unsafe_allow_html=True)
        st.markdown("<p style='color:#838282;font-size:0.9rem;margin-bottom:1rem;'>Upload a noisy video of a person speaking. MAVISE uses lip-reading to reconstruct clean audio.</p>", unsafe_allow_html=True)
        video_file = st.file_uploader("Video File (MP4, AVI)", type=["mp4", "avi", "mov"])
        audio_file = st.file_uploader("External Noisy Audio (optional — defaults to video track)", type=["wav", "mp3"])
        st.markdown("</div>", unsafe_allow_html=True)

        with st.expander("⚙ Advanced Settings"):
            st.slider("Noise Reduction Aggressiveness", 0.0, 1.0, 0.8, 0.1)
            st.selectbox("AI Model", ["MAVISE v2.1 (Recommended)", "MAVISE v1.0 (Legacy)"])
            st.checkbox("Enable High-Fidelity Output", value=True)

        if video_file is not None:
            st.video(video_file)
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("◼ Enhance Speech", use_container_width=True, type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                status_text.markdown("**Initializing encoders...**")
                time.sleep(0.5)
                progress_bar.progress(30)
                status_text.markdown("**Processing audio-visual features...**")
                api_url = "http://localhost:8000/enhance"
                files = {"video": (video_file.name, video_file.getvalue(), "video/mp4")}
                if audio_file is not None:
                    files["audio"] = (audio_file.name, audio_file.getvalue(), "audio/wav")
                try:
                    response = requests.post(api_url, files=files)
                    progress_bar.progress(80)
                    status_text.markdown("**Finalizing output...**")
                    time.sleep(0.5)
                    if response.status_code == 200:
                        import zipfile, io
                        try:
                            zip_data = io.BytesIO(response.content)
                            with zipfile.ZipFile(zip_data, 'r') as zip_ref:
                                st.session_state["enhanced_video"] = zip_ref.read("enhanced_video.mp4")
                                st.session_state["subtitles_vtt"] = zip_ref.read("subtitles.vtt").decode("utf-8") if "subtitles.vtt" in zip_ref.namelist() else None
                        except zipfile.BadZipFile:
                            st.session_state["enhanced_video"] = response.content
                            st.session_state["subtitles_vtt"] = None
                        st.session_state["success"] = True
                        st.session_state["video_name"] = video_file.name
                        progress_bar.progress(100)
                        status_text.markdown("**Enhancement complete.**")
                        st.toast("Enhancement complete!", icon="✅")
                    else:
                        st.error(f"API error: {response.text}")
                        status_text.empty(); progress_bar.empty()
                except Exception as e:
                    st.error(f"Cannot reach API: {e}")
                    status_text.empty(); progress_bar.empty()
        elif audio_file is not None:
            st.warning("MAVISE requires the speaker's **video file** for lip-reading. Please upload the video first.")

    with col2:
        st.markdown("<div class='mv-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-label'>Output</div>", unsafe_allow_html=True)
        st.markdown("<h3 style='margin-bottom:0.5rem;'>Enhanced Result</h3>", unsafe_allow_html=True)
        if "enhanced_video" in st.session_state and st.session_state.get("success"):
            st.success("Enhancement and audio merge complete.")
            subtitles = None
            if st.session_state.get("subtitles_vtt"):
                import io
                subtitles = {"English": io.BytesIO(st.session_state["subtitles_vtt"].encode('utf-8'))}
            st.video(st.session_state["enhanced_video"], format="video/mp4", subtitles=subtitles)
            col_a, col_b = st.columns(2)
            with col_a:
                st.download_button(
                    label="↓ Download Video",
                    data=st.session_state["enhanced_video"],
                    file_name=f"enhanced_{st.session_state.get('video_name', 'video.mp4')}",
                    mime="video/mp4", use_container_width=True
                )
            with col_b:
                if st.button("Save to Account", use_container_width=True, key="save_btn"):
                    save_name = f"enhanced_{uuid.uuid4().hex[:8]}.mp4"
                    save_path = os.path.join(SAVED_VIDEOS_DIR, save_name)
                    with open(save_path, "wb") as f:
                        f.write(st.session_state["enhanced_video"])
                    if st.session_state.get("subtitles_vtt"):
                        with open(save_path.replace(".mp4", ".vtt"), "w", encoding="utf-8") as f:
                            f.write(st.session_state["subtitles_vtt"])
                    save_video_record(st.session_state.user_id, st.session_state.get("video_name", "Unknown.mp4"), save_path)
                    st.toast("Saved to your account history!", icon="💾")
        else:
            st.info("Awaiting upload and processing…")
        st.markdown("</div>", unsafe_allow_html=True)

elif nav == "My Saved Videos":
    st.markdown("<div class='section-label fade-up'>Library</div>", unsafe_allow_html=True)
    st.markdown(echo("Saved", "4.5rem"), unsafe_allow_html=True)
    st.markdown("<p style='font-family:Satoshi;color:#838282;margin:1rem 0 2rem;font-size:1rem;'>Your enhanced video history.</p>", unsafe_allow_html=True)

    videos = get_user_videos(st.session_state.user_id)
    if not videos:
        st.info("No saved videos yet. Enhance a video in the Studio and save it here.")
    else:
        cols = st.columns(2)
        for idx, (vid_id, og_name, file_path, created_at) in enumerate(videos):
            with cols[idx % 2]:
                st.markdown("<div class='mv-card'>", unsafe_allow_html=True)
                st.markdown(f"<div class='section-label'>{created_at}</div>", unsafe_allow_html=True)
                st.markdown(f"<h4 style='margin-bottom:0.8rem;'>{og_name}</h4>", unsafe_allow_html=True)
                if os.path.exists(file_path):
                    vtt_path = file_path.replace(".mp4", ".vtt")
                    subtitles = None
                    if os.path.exists(vtt_path):
                        with open(vtt_path, "rb") as f:
                            subtitles = {"English": f.read()}
                    st.video(file_path, subtitles=subtitles)
                    with open(file_path, "rb") as f:
                        st.download_button(
                            label="↓ Download",
                            data=f.read(),
                            file_name=f"history_{og_name}",
                            mime="video/mp4",
                            key=f"dl_{vid_id}",
                            use_container_width=True
                        )
                else:
                    st.error("File not found on disk.")
                st.markdown("</div>", unsafe_allow_html=True)

import streamlit as st
import requests
import json
import time
import base64
import os

import streamlit as st

st.markdown("""
<style>

/* Fix selectbox gap */
div[data-baseweb="select"] > div {
    border-radius: 10px !important;
    border: 1px solid #d1d5db !important;
    height: 48px !important;
}

/* Remove inner divider (gap) */
div[data-baseweb="select"] > div > div {
    border: none !important;
}

/* Align dropdown arrow */
div[data-baseweb="select"] svg {
    margin: 0 !important;
}

/* Match input style */
input {
    height: 48px !important;
    border-radius: 10px !important;
}

</style>
""", unsafe_allow_html=True)
# ── Encode company logo as base64 for embedding (works when deployed) ──
def get_logo_base64():
    logo_path = os.path.join(os.path.dirname(__file__), "Logo", "llm.png")
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None

LOGO_B64 = get_logo_base64()

# Set page config for a premium, clean look
st.set_page_config(
    page_title="LinkedIn Post Generator",
    page_icon="💼",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── Load External CSS ──────────────────────────────────────────────────
def load_css(file_name):
    if os.path.exists(file_name):
        with open(file_name, "r") as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

load_css("style.css")

# ── Header with Company Logo on top, title below ───────────────────────
if LOGO_B64:
    logo_tag = f'<img src="data:image/png;base64,{LOGO_B64}" alt="Company Logo" style="width:88px; height:88px; border-radius:20px; object-fit:contain; display:block; margin:0 auto; box-shadow: 0 8px 24px rgba(10,102,194,0.15), 0 2px 6px rgba(0,0,0,0.04);" />'
else:
    logo_tag = '<div style="font-size:4rem; line-height:1;">💼</div>'

st.markdown(
    f"""
    <div style="width:100%; display:flex; flex-direction:column; align-items:center; justify-content:center; margin:0.5rem 0 1.5rem 0; padding:0; gap:0.85rem;">
        {logo_tag}
        <h1 style="font-family:'Inter', sans-serif; font-weight:600; font-size:1.5rem; color:#0f172a; margin:0; padding:0; letter-spacing:-0.025em; line-height:1; text-align:center; transform:translateX(8px);">
            Post Generator
        </h1>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("""
<style>

/* Outer selectbox */
div[data-baseweb="select"] > div {
    border-radius: 10px !important;
    border: 1px solid #d1d5db !important;
    height: 48px !important;
    overflow: hidden !important;   /* KEY FIX */
}

/* Remove inner divider */
div[data-baseweb="select"] > div > div {
    border: none !important;
    background: transparent !important;
}

/* Make arrow area blend */
div[data-baseweb="select"] svg {
    margin-right: 6px !important;
}

/* Remove visual split */
div[data-baseweb="select"] > div > div:last-child {
    background: transparent !important;
}

/* Match input */
input {
    height: 48px !important;
    border-radius: 10px !important;
}

</style>
""", unsafe_allow_html=True)

WEBHOOK_URL = 'https://n8n.llmatscale.ai/webhook-test/e1e9a75e-172b-4b25-93ba-e1f27744a78c'

'https://n8n.llmatscale.ai/webhook/e1e9a75e-172b-4b25-93ba-e1f27744a78c'

# 

# ── Form Inputs ─────────────────────────────────────────────────────────
user_prompt = st.text_input("Topic *", placeholder="Enter the content topic")
post_type = st.selectbox("Post Type",["Select Post Type", "Image", "Technical Blog","Architecture Diagram","Job Post","Event Post"])
platform = st.selectbox(
    "Select Platform ",
    ["LinkedIn","Hashnode","Substack","Dev"]
) 

article_data = ""
if post_type == "image":
    article_data = st.text_input("Image URL (Optional)", placeholder="https://example.com/image.png")
elif post_type == "article":
    article_data = st.text_input("Article URL (Optional)", placeholder="https://example.com/article")
elif post_type == "diagram":
    article_data = st.text_input("Diagram URL (Optional)", placeholder="https://example.com/diagram")
elif post_type == "jobpost":
    article_data = st.text_area(
    "Enter Job Details (Flexible Input)",
    placeholder="Example: We are hiring a frontend developer at ABC Tech in Chennai with React skills..."
)
elif post_type == "eventpost":
    article_data = st.text_input("Event Details (Optional)", placeholder="Enter the event details")

def validate_inputs():
    if not user_prompt.strip():
        return False
    if post_type == "Select Post Type":
        return False
    if not platform:
        return False
    return True

# ── Loading Step HTML Generator ─────────────────────────────────────────
def build_loading_html(active_step=0):
    steps_data = [
        ("⚡", "Connecting to n8n..."),
        ("🤖", "AI generating content..."),
        ("📝", "Formatting post..."),
        ("✉️", "We’ve sent an approval email to admin@llmatscale.ai. Kindly check your inbox and approve or reject the post..."),
        ("🚀", "Publishing to LinkedIn..."),
    ]
    status_messages = [
        "Connecting to n8n...",
        "AI is generating your content...",
        "Formatting your post...",
        "We’ve sent an approval email to admin@llmatscale.ai. Kindly check your inbox and approve or reject the post...",
        "Publishing to LinkedIn...",
    ]
    steps_html = ""
    for i, (icon, label) in enumerate(steps_data):
        if i < active_step:
            cls = "wf-step done"
            icon_display = "✓"
        elif i == active_step:
            cls = "wf-step active"
            icon_display = icon
        else:
            cls = "wf-step"
            icon_display = icon
        steps_html += f'<div class="{cls}"><span class="wf-icon">{icon_display}</span><span>{label}</span></div>'

    status_text = status_messages[min(active_step, len(status_messages) - 1)]
    return f"""
<div class="loading-overlay">
  <div class="loading-container">
    <div class="orbs"><div class="orb"></div><div class="orb"></div><div class="orb"></div></div>
    <div class="loading-text">{status_text}</div>
    <div class="loading-progress-track"><div class="loading-progress-fill"></div></div>
    <div class="workflow-steps">{steps_html}</div>
    <div class="loading-sub">This may take a moment</div>
  </div>
</div>
"""

# ── Submit Button ───────────────────────────────────────────────────────
submitted = st.button("Generate & Publish", use_container_width=True)

if submitted:
    if not validate_inputs():
        st.error("Please fill out all required fields marked with *.")
    else:
        payload = {
            "user_prompt": user_prompt.strip(),
            "post_type": post_type.strip(),
            "article": article_data.strip(),
            "platform": platform
        }

        # Show step-by-step loading overlay
        loader = st.empty()

        # Step 0: Connecting
        loader.markdown(build_loading_html(0), unsafe_allow_html=True)
        time.sleep(1)

        # Step 1: AI Generating (runs during actual API call)
        loader.markdown(build_loading_html(1), unsafe_allow_html=True)
        
        # Step 2: Formatting
        loader.markdown(build_loading_html(2), unsafe_allow_html=True)
        time.sleep(0.8)
        
        loader.markdown(build_loading_html(3), unsafe_allow_html=True)
        time.sleep(5)

        try:
            response = requests.post(WEBHOOK_URL, json=payload, headers={"Content-Type": "application/json"})

          
            

            # # Step 3: Publishing
            # loader.markdown(build_loading_html(3), unsafe_allow_html=True)
            # time.sleep(0.6)

            # # Clear overlay
            # loader.empty()
            # Step 3: Approval (simulated)
            

            # Step 4: Publishing (NEW)
            loader.markdown(build_loading_html(4), unsafe_allow_html=True)

            with st.spinner("Publishing your post to LinkedIn..."):
                time.sleep(2)

            # Then clear
            loader.empty()

            if not response.ok:
                if response.status_code == 524:
                    st.error("⌛ **N8N Connection Timeout**")
                    st.info("The workflow started but took too long to respond. Please check your n8n dashboard to see if the process finished correctly.")
                else:
                    st.error(f"⚠️ Server Error — Status {response.status_code}")

                with st.expander("Show Technical Details"):
                    st.code(response.text[:1000] + ("..." if len(response.text) > 1000 else ""), language="html")
            else:
                try:
                    data = response.json()
                    if isinstance(data, dict):
                        post_type_resp = data.get("post_type", "")
                        is_success = data.get("success", False)
                        message = data.get("message", "")

                        if is_success:
                            st.success(f"✅ {message}")
                            if post_type_resp == "image":
                                title = data.get("title", "")
                                if title:
                                    st.info(f"📌 **Title:** {title}")
                            elif post_type_resp == "article":
                                title = data.get("title", "")
                                article_url = data.get("article_url", "")
                                if title:
                                    st.info(f"📌 **Title:** {title}")
                                if article_url:
                                    st.info(f"🔗 **Article URL:** {article_url}")
                        else:
                            st.warning(f"⚠️ {message}")
                    else:
                        st.success("✅ Published to LinkedIn successfully!")
                except ValueError:
                    st.success("✅ Response received from n8n.")

        except Exception as e:
            loader.empty()
            st.error("❌ An error occurred while connecting to the webhook.")
            st.error(str(e))

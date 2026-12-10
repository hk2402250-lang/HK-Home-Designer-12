import csv
from datetime import datetime, timezone
import os
from pathlib import Path
from typing import Any
from urllib.parse import quote

from groq import Groq
import streamlit as st

# -----------------------------------------------------------------------------
# PAGE CONFIGURATION & CUSTOM STYLING
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="HK Home Designer | Architectural Studio",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

/* Hero Banner */
.hero-box {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #334155 100%);
    padding: 2.5rem;
    border-radius: 16px;
    border: 1px solid rgba(212, 175, 55, 0.35);
    color: #f8fafc;
    margin-bottom: 1.5rem;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25);
}
.hero-title {
    font-family: 'Playfair Display', serif;
    font-size: 2.6rem;
    font-weight: 700;
    color: #f59e0b;
    margin-bottom: 0.4rem;
}
.hero-subtitle {
    font-size: 1.15rem;
    color: #e2e8f0;
    margin-bottom: 1rem;
}
.hero-badge {
    display: inline-block;
    background: rgba(245, 158, 11, 0.15);
    color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.4);
    padding: 0.35rem 0.85rem;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 600;
}

/* Service & Portfolio Cards */
.studio-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 1.4rem;
    height: 100%;
    transition: transform 0.2s ease, border-color 0.2s ease;
    color: #f1f5f9;
    margin-bottom: 1rem;
}
.studio-card:hover {
    transform: translateY(-3px);
    border-color: #f59e0b;
}
.card-icon {
    font-size: 1.6rem;
    color: #f59e0b;
    margin-bottom: 0.5rem;
}
.card-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #ffffff;
    margin-bottom: 0.4rem;
}
.card-desc {
    font-size: 0.92rem;
    color: #cbd5e1;
    margin-bottom: 0.9rem;
    line-height: 1.5;
}
.price-tag {
    display: inline-block;
    background: rgba(16, 185, 129, 0.15);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    padding: 0.25rem 0.7rem;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 600;
}
.tier-premium {
    background: rgba(245, 158, 11, 0.15);
    color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.35);
}
.category-pill {
    display: inline-block;
    background: #334155;
    color: #e2e8f0;
    padding: 0.2rem 0.65rem;
    border-radius: 6px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-bottom: 0.5rem;
}

/* Process Step */
.step-box {
    background: #0f172a;
    border-left: 4px solid #f59e0b;
    padding: 1rem 1.25rem;
    border-radius: 0 10px 10px 0;
    margin-bottom: 0.8rem;
    color: #f8fafc;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# STUDIO DATA & CONFIGURATION
# -----------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
HERO_IMAGE = HERE / "building-hero.png"
INQUIRIES_CSV = HERE / "inquiries.csv"

STUDIO_CONFIG: dict[str, Any] = {
    "brand": "HK Home Designer",
    "tagline": "Your Vision, Our Design — Building Dreams, One Home at a Time.",
    "owner_role": "Freelance Architect & Home Designer",
    "location": "Pakistan, working with clients worldwide",
    "currency": "PKR",
    "whatsapp": "923255251561",
    "email": "hk2402250@gmail.com",
    "phone": "+92 325 5251561",
    "social": {
        "Instagram": "https://instagram.com/",
        "Facebook": "https://facebook.com/",
        "LinkedIn": "https://linkedin.com/",
        "YouTube": "https://youtube.com/",
    },
}

SERVICES: list[dict[str, Any]] = [
    {
        "id": "2d-floor-plans",
        "icon": "▦",
        "name": "2D House Floor Plans",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Clear, dimensioned layouts planned around how your family lives.",
    },
    {
        "id": "3d-visualization",
        "icon": "◈",
        "name": "3D House Design & Visualization",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "See your home in 3D before a single brick is laid.",
    },
    {
        "id": "modern-architecture",
        "icon": "⌂",
        "name": "Modern Home Architecture",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Clean lines, natural light and smart use of space.",
    },
    {
        "id": "luxury-villa",
        "icon": "♛",
        "name": "Luxury Villa Design",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "Elegant, spacious villas with a premium finish.",
    },
    {
        "id": "interior-design",
        "icon": "✦",
        "name": "Interior Design",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "Layouts, finishes and details that make rooms feel right.",
    },
    {
        "id": "exterior-design",
        "icon": "▣",
        "name": "Exterior Design",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Facades, entrances and outdoor spaces that stand out.",
    },
    {
        "id": "building-plans",
        "icon": "▤",
        "name": "Residential Building Plans",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Working plans prepared for construction.",
    },
    {
        "id": "custom-home",
        "icon": "✎",
        "name": "Custom Home Design",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "A home shaped entirely by your requirements.",
    },
]

PORTFOLIO: list[dict[str, Any]] = [
    {
        "id": "proj-1",
        "title": "Modern Family House",
        "category": "Houses",
        "description": "Photorealistic exterior visualization of a contemporary family home.",
        "image": "building-hero.png",
    },
    {
        "id": "proj-2",
        "title": "Luxury Villa with Pool",
        "category": "Villas",
        "description": "Sample concept with a columned entrance and private courtyard pool.",
        "image": "",
    },
    {
        "id": "proj-3",
        "title": "3-Bedroom Floor Plan",
        "category": "Floor plans",
        "description": "Sample 2D layout with labelled rooms, ventilation shafts, and dimensions.",
        "image": "",
    },
    {
        "id": "proj-4",
        "title": "3D Massing Study",
        "category": "3D models",
        "description": "Sample isometric view of a two-level modern residence.",
        "image": "",
    },
    {
        "id": "proj-5",
        "title": "Split-Level Home",
        "category": "Houses",
        "description": "Sample concept with staggered volumes and rooftop terrace.",
        "image": "",
    },
    {
        "id": "proj-6",
        "title": "Garden Villa",
        "category": "Villas",
        "description": "Sample concept with a wide, symmetrical front facade.",
        "image": "",
    },
    {
        "id": "proj-7",
        "title": "Compact Family Plan (5 Marla)",
        "category": "Floor plans",
        "description": "Smart, space-saving 2D layout tailored for compact urban plots.",
        "image": "",
    },
    {
        "id": "proj-8",
        "title": "3D Courtyard Model",
        "category": "3D models",
        "description": "Sample isometric view of a single-level open-courtyard home.",
        "image": "",
    },
]

PROCESS_STEPS: list[dict[str, str]] = [
    {"title": "1. Discuss Client Requirements", "detail": "We talk through your needs, plot dimensions (Marla/Kanal/Sq.ft), and budget."},
    {"title": "2. Create the Concept", "detail": "I sketch initial layout and architectural style ideas for your approval."},
    {"title": "3. Develop the Floor Plan", "detail": "The chosen concept becomes a detailed, dimensioned 2D working plan."},
    {"title": "4. Prepare 3D Designs", "detail": "You see your home's exterior and interior from every angle in 3D."},
    {"title": "5. Deliver the Final Project", "detail": "You receive complete, organized construction-ready files."},
]

REVIEWS: list[dict[str, str]] = [
    {"quote": "HK Home Designer turned our 10 Marla plot idea into a practical, sunlit family home layout.", "author": "Residential Client — Lahore"},
    {"quote": "Very clear 2D drawings and fast revisions. The 3D front elevation helped our contractor immediately.", "author": "Villa Client — Islamabad"},
    {"quote": "Professional communication on WhatsApp and realistic pricing for international clients.", "author": "Overseas Client — UK"},
]


# -----------------------------------------------------------------------------
# HELPER FUNCTIONS
# -----------------------------------------------------------------------------
def format_price(amount: int | None, tier: str) -> str:
    if amount is None:
        return "Contact for a quote"
    return f"From {STUDIO_CONFIG['currency']} {amount:,} ({tier.capitalize()})"


def build_whatsapp_url(message: str) -> str:
    return f"https://wa.me/{STUDIO_CONFIG['whatsapp']}?text={quote(message)}"


def build_mailto_url(subject: str, body: str) -> str:
    return f"mailto:{STUDIO_CONFIG['email']}?subject={quote(subject)}&body={quote(body)}"


def save_inquiry(payload: dict[str, str]) -> dict[str, Any]:
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "kind": payload.get("kind", "Project inquiry").strip() or "Project inquiry",
        "name": payload["name"].strip(),
        "email": payload["email"].strip(),
        "project_type": payload.get("project_type", "").strip(),
        "budget": payload.get("budget", "Not sure yet").strip() or "Not sure yet",
        "message": payload["message"].strip(),
    }

    is_new_file = not INQUIRIES_CSV.exists()
    with INQUIRIES_CSV.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(record.keys()))
        if is_new_file:
            writer.writeheader()
        writer.writerow(record)

    formatted_text = (
        f"{record['kind']} for {STUDIO_CONFIG['brand']}\n"
        f"Name: {record['name']}\n"
        f"Email: {record['email']}\n"
        f"Project type: {record['project_type'] or '-'}\n"
        f"Budget: {record['budget']}\n"
        f"Details: {record['message']}"
    )

    return {
        "saved_to": str(INQUIRIES_CSV.name),
        "record": record,
        "whatsapp_url": build_whatsapp_url(formatted_text),
        "mailto_url": build_mailto_url(record["kind"], formatted_text),
    }


def get_groq_api_key() -> str:
    """Safely fetch Groq API Key from Streamlit Secrets, Environment, or Sidebar."""
    if "GROQ_API_KEY" in st.secrets:
        return st.secrets["GROQ_API_KEY"]
    if os.environ.get("GROQ_API_KEY"):
        return os.environ["GROQ_API_KEY"]
    return st.session_state.get("user_groq_key", "")


# -----------------------------------------------------------------------------
# SIDEBAR (NAVIGATION, CONTACT & GROQ API SETTINGS)
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"## 🏛️ {STUDIO_CONFIG['brand']}")
    st.caption(STUDIO_CONFIG["owner_role"])
    st.divider()

    st.markdown("### 📞 Direct Contact")
    st.markdown(f"**Phone:** `{STUDIO_CONFIG['phone']}`")
    st.markdown(f"**Email:** [{STUDIO_CONFIG['email']}](mailto:{STUDIO_CONFIG['email']})")

    wa_default = build_whatsapp_url("Hello HK Home Designer, I would like to discuss a home design project.")
    st.link_button("💬 Chat on WhatsApp", wa_default, use_container_width=True, type="primary")

    st.divider()
    st.markdown("### 🤖 Groq AI Settings")
    if not ("GROQ_API_KEY" in st.secrets or os.environ.get("GROQ_API_KEY")):
        user_key = st.text_input(
            "Enter Groq API Key",
            type="password",
            placeholder="gsk_...",
            help="Get a free API key at console.groq.com or add GROQ_API_KEY in Streamlit Secrets.",
        )
        if user_key:
            st.session_state["user_groq_key"] = user_key
    else:
        st.success("Groq API Key loaded from server secrets ✅")

    selected_model = st.selectbox(
        "AI Architect Model",
        options=["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        index=0,
    )

    st.divider()
    st.markdown("### 🌐 Socials")
    cols_soc = st.columns(2)
    for idx, (platform, url) in enumerate(STUDIO_CONFIG["social"].items()):
        cols_soc[idx % 2].markdown(f"[{platform}]({url})")


# -----------------------------------------------------------------------------
# HERO SECTION
# -----------------------------------------------------------------------------
hero_col1, hero_col2 = st.columns([1.35, 1], gap="large")

with hero_col1:
    st.markdown(
        f"""
        <div class="hero-box">
            <div class="hero-badge">✦ {STUDIO_CONFIG['location']}</div>
            <div class="hero-title">{STUDIO_CONFIG['brand']}</div>
            <div class="hero-subtitle">{STUDIO_CONFIG['tagline']}</div>
            <p style="color:#cbd5e1; font-size:0.95rem; line-height:1.6;">
                From precision 2D floor plans (5 Marla, 10 Marla, 1 Kanal & custom plots) to photorealistic 
                3D exterior elevations and luxury villa concepts—we craft spaces built around your lifestyle.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with hero_col2:
    if HERO_IMAGE.exists():
        st.image(str(HERO_IMAGE), caption="Modern Family Residence — HK Home Designer", use_container_width=True)
    else:
        st.info("💡 Tip: Place `building-hero.png` in your GitHub repository root to display your featured architectural render here.")

# -----------------------------------------------------------------------------
# MAIN TABS
# -----------------------------------------------------------------------------
tab_ai, tab_services, tab_portfolio, tab_process, tab_hire = st.tabs(
    [
        "🤖 AI Home Design Consultant (Groq)",
        "📐 Services & Pricing",
        "🖼️ Portfolio",
        "🧭 Design Process & Reviews",
        "📩 Hire Me / Submit Inquiry",
    ]
)

# --- TAB 1: GROQ AI ARCHITECTURAL ASSISTANT ---
with tab_ai:
    st.subheader("🤖 Ask HK AI Architectural Assistant")
    st.write(
        "Describe your plot size (e.g., *5 Marla, 10 Marla, 1 Kanal, or 40x60 ft*), number of bedrooms, "
        "or style preference. Our Groq-powered AI consultant will suggest room layouts, design tips, and the right HK Home Designer package."
    )

    # Quick Prompt Chips
    q_cols = st.columns(3)
    quick_prompt = None
    if q_cols[0].button("🏠 Plan a 5 Marla 3-Bed House", use_container_width=True):
        quick_prompt = "Suggest a smart 2D floor plan layout for a 5 Marla double-story house in Pakistan with 3 bedrooms, car porch, and modern elevation."
    if q_cols[1].button("🏰 1 Kanal Luxury Villa Ideas", use_container_width=True):
        quick_prompt = "Give me architectural design ideas and room zoning for a 1 Kanal modern luxury villa with a courtyard and double-height lobby."
    if q_cols[2].button("💰 Which HK Package Do I Need?", use_container_width=True):
        quick_prompt = "I have an empty plot and want both floor plans and a 3D front elevation before starting construction. Which HK Home Designer services and starting prices apply?"

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Assalam-o-Alaikum & Welcome to **HK Home Designer**! 🏛️\n\n"
                    "Tell me about your plot dimensions, preferred architectural style (Modern, Spanish, Minimalist, Luxury Villa), "
                    "or room requirements—and I will help you plan your dream home and estimate which design service fits best."
                ),
            }
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask about floor plans, 3D elevation ideas, room sizes, or pricing...")
    prompt_to_send = quick_prompt or user_input

    if prompt_to_send:
        st.session_state.messages.append({"role": "user", "content": prompt_to_send})
        with st.chat_message("user"):
            st.markdown(prompt_to_send)

        api_key = get_groq_api_key()
        if not api_key:
            with st.chat_message("assistant"):
                st.warning(
                    "⚠️ Please enter your **Groq API Key** in the left sidebar (or add `GROQ_API_KEY` to Streamlit Cloud Secrets) to chat with the AI Design Consultant."
                )
        else:
            services_context = "\n".join(
                f"- {s['name']}: {s['summary']} ({format_price(s['starting_price'], s['tier'])})"
                for s in SERVICES
            )
            system_prompt = f"""
            You are the official AI Architectural Consultant for '{STUDIO_CONFIG['brand']}' ({STUDIO_CONFIG['tagline']}).
            Owner Role: {STUDIO_CONFIG['owner_role']} based in {STUDIO_CONFIG['location']}.
            Contact: WhatsApp {STUDIO_CONFIG['phone']}, Email {STUDIO_CONFIG['email']}.
            
            Available Services & Starting Prices (Currency: {STUDIO_CONFIG['currency']}):
            {services_context}
            
            Guidelines:
            - Be warm, practical, architectural, and concise.
            - Help clients brainstorm room dimensions, zoning (ground floor vs first floor), ventilation, natural light, and facade styles (suitable for Pakistani and international plots like Marla, Kanal, or sq. ft.).
            - Recommend the relevant HK Home Designer service(s) and mention starting prices naturally.
            - Invite them to submit their project in the 'Hire Me / Submit Inquiry' tab or message directly on WhatsApp ({STUDIO_CONFIG['phone']}).
            """

            with st.chat_message("assistant"):
                try:
                    client = Groq(api_key=api_key)
                    api_messages = [{"role": "system", "content": system_prompt}] + [
                        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
                    ]
                    stream = client.chat.completions.create(
                        model=selected_model,
                        messages=api_messages,
                        temperature=0.65,
                        max_tokens=1024,
                        stream=True,
                    )

                    def stream_generator():
                        for chunk in stream:
                            delta = chunk.choices[0].delta.content
                            if delta:
                                yield delta

                    full_reply = st.write_stream(stream_generator())
                    st.session_state.messages.append({"role": "assistant", "content": full_reply})
                except Exception as exc:
                    st.error(f"Groq API Error: {exc}")


# --- TAB 2: SERVICES & PRICING ---
with tab_services:
    st.subheader("📐 Architectural & Home Design Services")
    st.write("Transparent starting packages tailored for residential plots, renovations, and custom villas.")

    cols = st.columns(2, gap="medium")
    for idx, svc in enumerate(SERVICES):
        tier_class = "price-tag tier-premium" if svc["tier"] == "premium" else "price-tag"
        price_label = format_price(svc["starting_price"], svc["tier"])
        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="studio-card">
                    <div class="card-icon">{svc['icon']}</div>
                    <div class="card-title">{svc['name']}</div>
                    <div class="card-desc">{svc['summary']}</div>
                    <span class="{tier_class}">{price_label}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


# --- TAB 3: PORTFOLIO ---
with tab_portfolio:
    st.subheader("🖼️ Design Portfolio & Concepts")
    categories = ["All"] + list(dict.fromkeys(item["category"] for item in PORTFOLIO))
    selected_cat = st.radio("Filter by Category:", categories, horizontal=True)

    filtered = (
        PORTFOLIO
        if selected_cat == "All"
        else [p for p in PORTFOLIO if p["category"].lower() == selected_cat.lower()]
    )

    p_cols = st.columns(2, gap="medium")
    for idx, proj in enumerate(filtered):
        with p_cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"<span class='category-pill'>{proj['category']}</span>", unsafe_allow_html=True)
                st.markdown(f"#### {proj['title']}")
                if proj["image"] and (HERE / proj["image"]).exists():
                    st.image(str(HERE / proj["image"]), use_container_width=True)
                st.write(proj["description"])


# --- TAB 4: PROCESS & REVIEWS ---
with tab_process:
    proc_col, rev_col = st.columns([1.2, 1], gap="large")

    with proc_col:
        st.subheader("🧭 5-Step Design Process")
        for step in PROCESS_STEPS:
            st.markdown(
                f"""
                <div class="step-box">
                    <strong>{step['title']}</strong><br>
                    <span style="color:#cbd5e1; font-size:0.92rem;">{step['detail']}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with rev_col:
        st.subheader("⭐ Client Feedback")
        for rev in REVIEWS:
            with st.container(border=True):
                st.markdown(f"“*{rev['quote']}*”")
                st.caption(f"— **{rev['author']}**")


# --- TAB 5: HIRE ME / INQUIRY FORM ---
with tab_hire:
    st.subheader("📩 Start Your Home Design Project")
    st.write("Fill out your plot and project details below to generate an instant WhatsApp/Email brief and save your inquiry.")

    with st.form("inquiry_form", clear_on_submit=False):
        f_col1, f_col2 = st.columns(2)
        with f_col1:
            name = st.text_input("Your Name *", placeholder="e.g., Ahmed Khan")
            project_type = st.selectbox(
                "Project Type",
                [
                    "2D House Floor Plans",
                    "3D House Design & Visualization",
                    "Modern Home Architecture",
                    "Luxury Villa Design",
                    "Interior Design",
                    "Exterior Design",
                    "Residential Building Plans",
                    "Custom Home Design",
                ],
            )
        with f_col2:
            email = st.text_input("Email Address *", placeholder="you@example.com")
            budget = st.selectbox(
                "Estimated Design / Project Budget",
                [
                    "Not sure yet",
                    "PKR 10,000 – 25,000 (Design Package)",
                    "PKR 25,000 – 50,000 (Full 2D + 3D Package)",
                    "Under 500,000 PKR",
                    "500,000 to 2,000,000 PKR",
                    "2,000,000 PKR and above",
                    "Under USD 2,000",
                    "USD 2,000 and above",
                ],
            )

        message = st.text_area(
            "Plot Size & Requirements *",
            placeholder="Example: 10 Marla corner plot in Lahore. Need 4 bedrooms, double-height lounge, dirty kitchen, and modern front elevation...",
            height=130,
        )

        submitted = st.form_submit_button("🚀 Submit Inquiry & Generate WhatsApp Link", type="primary")

    if submitted:
        if not name.strip() or not email.strip() or not message.strip():
            st.error("Please fill in your **Name**, **Email**, and **Requirements**.")
        else:
            result = save_inquiry(
                {
                    "kind": "Project inquiry",
                    "name": name,
                    "email": email,
                    "project_type": project_type,
                    "budget": budget,
                    "message": message,
                }
            )
            st.success(f"✅ Thank you, **{name}**! Your inquiry has been recorded.")
            btn_c1, btn_c2 = st.columns(2)
            btn_c1.link_button("📲 Send Directly via WhatsApp", result["whatsapp_url"], use_container_width=True, type="primary")
            btn_c2.link_button("✉️ Send via Email", result["mailto_url"], use_container_width=True)

    # Optional Admin View for Saved Inquiries
    if INQUIRIES_CSV.exists():
        with st.expander("📂 View Submitted Session Inquiries"):
            with INQUIRIES_CSV.open("r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            if rows:
                st.dataframe(rows, use_container_width=True)
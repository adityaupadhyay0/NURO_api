import streamlit as st
import requests
import time
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Pro SaaS Configuration
API_URL = "http://localhost:8000"
st.set_page_config(page_title="NeuroMark Pro SaaS", layout="wide", initial_sidebar_state="expanded")

# UI Styling
st.markdown("""
    <style>
    .main { background-color: #f7f9fc; }
    .stMetric { background-color: #ffffff; padding: 20px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
    .ai-card { background-color: #f0f9ff; padding: 25px; border-radius: 15px; border-left: 6px solid #0284c7; margin: 15px 0; font-size: 1.1em; color: #0c4a6e; }
    .stTabs [data-baseweb="tab-list"] { gap: 30px; border-bottom: 2px solid #e2e8f0; }
    .stTabs [data-baseweb="tab"] { font-size: 16px; font-weight: 700; height: 60px; }
    </style>
    """, unsafe_allow_html=True)

# Authentication Helper
def get_auth_headers():
    if "token" in st.session_state:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}

# Application Sidebar (Workspace & Context)
with st.sidebar:
    st.image("https://img.icons8.com/clouds/100/000000/brain.png")
    st.title("NeuroMark Pro")

    st.subheader("🔐 Authentication")
    if "token" not in st.session_state:
        with st.form("login_form"):
            user = st.text_input("Username")
            pwd = st.text_input("Password", type="password")
            if st.form_submit_button("Login"):
                try:
                    res = requests.post(f"{API_URL}/auth/token", data={"username": user, "password": pwd})
                    if res.status_code == 200:
                        st.session_state.token = res.json()["access_token"]
                        st.rerun()
                    else:
                        st.error("Invalid credentials")
                except:
                    st.error("Backend unreachable")
        if st.button("Register Default Marketer"):
             requests.post(f"{API_URL}/auth/register", json={"username": "marketer", "password": "marketer123"})
             st.info("Registered 'marketer' / 'marketer123'")
    else:
        st.success("Authenticated")
        if st.button("Logout"):
            del st.session_state.token
            st.rerun()

    st.divider()
    campaign_name = st.text_input("Active Project", "Default Campaign")
    st.divider()

    st.subheader("📚 Project History")
    try:
        campaigns = requests.get(f"{API_URL}/campaigns", headers=get_auth_headers()).json()
        for c in campaigns:
            if st.button(f"📁 {c['name']} ({c['task_count']})"):
                st.session_state.active_campaign = c['name']
    except:
        st.info("Start your first project.")

# Application Navigation
st.title("🧠 Neuro-Agent Command Center")
tab0, tab1, tab_batch, tab_hooks, tab_lab, tab_spy, tab2, tab3, tab4 = st.tabs(["🤖 Campaign Brain", "🚀 Predict & Optimize", "📊 Batch Ranking", "✍️ Hook Generator", "🧪 Neuro-Lab", "🕵️ Competitor Spy", "⚔️ Creative Battle Royale", "📊 Creative Strategy", "📉 Prediction vs. Reality"])

with tab0:
    st.header("🤖 Conversational Campaign Brain")
    st.markdown("Give your agent a goal, and let the multi-agent system develop your strategy.")

    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content": "I am your Campaign Brain. What is your goal today? (e.g. 'Beat my competitor in the luxury skincare niche' or 'Generate a high-ROAS TikTok script for Gen Z')"}]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])

    if goal := st.chat_input("Enter your marketing goal..."):
        st.session_state.messages.append({"role": "user", "content": goal})
        with st.chat_message("user"): st.markdown(goal)

        with st.spinner("Agents are collaborating..."):
            # Mock agent collaboration for UI
            time.sleep(2)
            response = f"I've coordinated with the **Neuro-Analyst** and **Creative Strategist**. For your goal: '{goal}', I recommend focusing on 'High-Urgency' hooks. \n\n**Proposed Plan:** \n1. Analyze top 3 competitor URLs. \n2. Generate 5 variations of the 'Scroll-Stop' hook. \n3. Optimize the landing page for 'Clarity'."
            st.session_state.messages.append({"role": "assistant", "content": response})
            with st.chat_message("assistant"):
                st.markdown(response)
                if st.button("🚀 1-Click Execute Strategy"):
                    st.success("Execution started! Check the strategy tab for the full report.")

with tab1:
    col1, col2 = st.columns([1, 2])

    with col1:
        st.header("1. Define Target Audience")
        age = st.selectbox("Age Range", ["18-24", "25-34", "35-44", "45-54", "55+"])
        platform = st.selectbox("Platform", ["Meta", "TikTok", "YouTube", "LinkedIn", "Google Display"])
        industry = st.selectbox("Industry", ["D2C", "SaaS", "Info Products", "Professional Services"])
        awareness = st.selectbox("Awareness Level", ["Cold", "Warm", "Hot"])
        persona = st.text_area("Synthetic Persona (AI-Derived)", help="Describe your niche audience (e.g. 'Eco-conscious Gen Z minimalist'). Leaving this empty uses standard demographics.")

        st.divider()
        st.header("2. Upload Creative")
        m_type = st.selectbox("Media Type", ["video", "audio", "text", "url"])

        uploaded_file = None
        text_input = None

        if m_type in ["video", "audio"]:
            uploaded_file = st.file_uploader(f"Choose {m_type}", type=["mp4", "wav", "mp3"])
        else:
            text_input = st.text_area("Input Content or URL")

        if st.button("🚀 Predict Winning Probability", type="primary"):
            files = None
            params = {
                "media_type": m_type,
                "campaign_name": campaign_name,
                "age": age,
                "platform": platform,
                "industry": industry,
                "awareness": awareness,
                "persona": persona
            }
            if uploaded_file: files = {"file": uploaded_file.getvalue()}
            if text_input: params["text_content"] = text_input

            with st.spinner("Simulating Audience Response..."):
                try:
                    response = requests.post(f"{API_URL}/analyze", params=params, files=files, headers=get_auth_headers())
                    if response.status_code == 200:
                        st.session_state.task_id = response.json()["task_id"]
                        st.success(f"Task ID: {st.session_state.task_id}")
                    else:
                        st.error(f"Error: {response.text}")
                except Exception as e:
                    st.error(f"API Connection Failed: {e}")

    with col2:
        if "task_id" in st.session_state:
            task_id = st.session_state.task_id
            try:
                res = requests.get(f"{API_URL}/results/{task_id}", headers=get_auth_headers()).json()
                if res["status"] == "processing":
                    st.info("🧠 Brain is thinking... (fsaverage5 simulation)")
                    st.progress(0.7)
                    time.sleep(3)
                    st.rerun()
                elif res["status"] == "completed":
                    data = res["data"]
                    df = pd.DataFrame(data["marketing_kpis"])
                    df["timestamp"] = data["timestamps"]

                    st.subheader("🎯 Predictive Performance Summary")

                    b_report = data.get("benchmark_report")
                    if b_report:
                        matched = b_report['context']
                        st.caption(f"📊 Benchmarked against: **{matched['matched_industry']} / {matched['matched_platform']} / {matched['matched_media']}** averages.")

                    k1, k2, k3, k4 = st.columns(4)

                    # Rating Colors
                    rating_colors = {
                        "Elite": "#10b981", # Emerald
                        "Above Average": "#3b82f6", # Blue
                        "Average": "#64748b", # Gray
                        "Below Average": "#f59e0b", # Orange
                        "At Risk": "#ef4444" # Red
                    }

                    def get_metric_html(label, value, key):
                        rating_info = b_report['ratings'].get(key) if b_report else None
                        if rating_info:
                            color = rating_colors.get(rating_info['rating'], "#64748b")
                            return f"""
                            <div style="background-color: white; padding: 15px; border-radius: 10px; border: 1px solid #e2e8f0; margin-bottom: 10px;">
                                <p style="color: #64748b; font-size: 0.8em; margin: 0;">{label}</p>
                                <h2 style="margin: 5px 0;">{value}</h2>
                                <p style="color: {color}; font-weight: bold; font-size: 0.9em; margin: 0;">
                                    {rating_info['rating']} ({rating_info['variance_pct']:+.1f}%)
                                </p>
                            </div>
                            """
                        return f"""
                        <div style="background-color: white; padding: 15px; border-radius: 10px; border: 1px solid #e2e8f0; margin-bottom: 10px;">
                            <p style="color: #64748b; font-size: 0.8em; margin: 0;">{label}</p>
                            <h2 style="margin: 5px 0;">{value}</h2>
                        </div>
                        """

                    # Winning Probability Large Gauge
                    win_prob = data.get("winning_probability", 0)
                    # st.metric("Winning Probability", f"{win_prob:.1f}%", help="Likelihood of this ad outperforming the platform average.")
                    st.markdown(get_metric_html("Winning Probability", f"{win_prob:.1f}%", "WinningProbability"), unsafe_allow_html=True)

                    c1, c2, c3, c4 = st.columns(4)
                    with c1: st.markdown(get_metric_html("Scroll-Stop Rate", f"{df['ScrollStopRate'].mean():.1f}%", "ScrollStopRate"), unsafe_allow_html=True)
                    with c2: st.markdown(get_metric_html("Purchase Intent", f"{df['PurchaseIntent'].mean():.1f}%", "PurchaseIntent"), unsafe_allow_html=True)
                    with c3: st.markdown(get_metric_html("Clarity Score", f"{df['Clarity'].mean():.1f}%", "Clarity"), unsafe_allow_html=True)
                    with c4: st.markdown(get_metric_html("Viral Potential", f"{df['ViralPotential'].mean():.1f}%", "ViralPotential"), unsafe_allow_html=True)

                    st.metric("Predicted Auction CPM", data.get("predicted_cpm", "$0.00"), help="Estimated cost per 1000 impressions based on segment competition.")

                    if "creative_fatigue" in data:
                        k1, k2, k3 = st.columns(3)
                        k1.metric("Fatigue Index", f"{data['creative_fatigue']['fatigue_index']:.1f}/100")
                        k2.metric("Est. Ad Life", f"{data['creative_fatigue']['estimated_days']} Days")
                        k3.metric("Creative Vibe", data.get("vibe_analysis", "Neutral"))

                    st.markdown("#### Predictive KPI Timeline")
                    st.line_chart(df.set_index("timestamp"))

                    with st.expander("🔍 MOMENT-OF-IMPACT (MOI) PEAKS"):
                        for peak in data.get("moi_analysis", []):
                            st.write(f"🔹 **{peak['type']}** at {peak['timestamp']:.1f}s (Value: {peak['value']:.1f}%)")

                    if "attention_heatmap" in data:
                        with st.expander("🔥 VISUAL ATTENTION HEATMAP"):
                            heat_data = np.array(data["attention_heatmap"])
                            fig_h, ax_h = plt.subplots(figsize=(10, 2))
                            sns.heatmap([heat_data[:100]], cmap="YlOrRd", ax=ax_h, cbar=False, xticklabels=False, yticklabels=False)
                            st.pyplot(fig_h)
                            st.caption("Simplified cortical attention map at peak engagement moment.")

                    st.session_state.active_results = res
                else:
                    st.error(f"Analysis Failed: {res.get('error')}")
            except:
                st.info("Loading results...")
        else:
            st.info("Upload content to unlock neurological insights.")

with tab_spy:
    st.header("🕵️ Competitor Neuro-Spy")
    st.markdown("Analyze competitor URLs to extract their 'Secret Sauce' and emotional hooks.")

    comp_url = st.text_input("Competitor Landing Page or Ad URL", "https://example-competitor.com")

    if st.button("🔍 Run Spy Analysis", type="primary"):
        with st.spinner("Decoding Competitor Strategy..."):
            try:
                # Use standard analyze endpoint but for URL
                params = {"media_type": "url", "text_content": comp_url, "campaign_name": "Spy Ops", "age": age, "platform": platform}
                resp = requests.post(f"{API_URL}/analyze", params=params, headers=get_auth_headers()).json()
                st.session_state.spy_task_id = resp["task_id"]
                st.success(f"Spy Task Initialized: {resp['task_id']}")
            except:
                st.error("Spy analysis failed.")

    if "spy_task_id" in st.session_state:
        try:
            spy_res = requests.get(f"{API_URL}/results/{st.session_state.spy_task_id}", headers=get_auth_headers()).json()
            if spy_res["status"] == "completed":
                st.subheader("🕵️ Spy Intelligence Report")
                col_s1, col_s2 = st.columns(2)
                col_s1.metric("Competitor Hook Strength", f"{spy_res['data']['marketing_kpis']['ScrollStopRate'][0]:.1f}%")
                col_s2.metric("Predicted Conversion Intent", f"{spy_res['data']['marketing_kpis']['PurchaseIntent'][0]:.1f}%")

                st.markdown(f'<div class="ai-card"><b>Secret Sauce (AI Analysis):</b><br>{spy_res["ai_advice"]}</div>', unsafe_allow_html=True)

                if "cro_report" in spy_res["data"]:
                    st.subheader("🚀 Predictive CRO Optimizer")
                    st.markdown(f'<div class="ai-card" style="border-left-color: #10b981;">{spy_res["data"]["cro_report"]}</div>', unsafe_allow_html=True)
            else:
                st.info("Spying in progress...")
        except:
            pass

with tab_hooks:
    st.header("✍️ AI Scroll-Stop Hook Generator")
    st.markdown("Generate 10x hooks tailored to your audience's neural profile.")

    p_desc = st.text_area("Product/Offer Description", "A luxury skincare brand that reduces wrinkles in 7 days.")

    if st.button("✨ Generate Viral Hooks", type="primary"):
        with st.spinner("Gemini is crafting hooks..."):
            try:
                h_res = requests.post(f"{API_URL}/generate_hooks", params={
                    "product_desc": p_desc,
                    "age": age,
                    "platform": platform,
                    "industry": industry
                }, headers=get_auth_headers()).json()
                st.markdown(f'<div class="ai-card">{h_res["hooks"]}</div>', unsafe_allow_html=True)
            except:
                st.error("Hook generation failed.")

with tab_lab:
    st.header("🧪 Neuro-Lab: Creative Asset Generation")
    st.markdown("Translate your neuro-optimized hooks into high-fidelity visual production briefs.")

    lab_hook = st.text_area("Input Hook (or copy from Generator)", "In just 7 days, watch your wrinkles vanish...")

    if st.button("🎨 Imagine Asset", type="primary"):
        with st.spinner("Generating visual parameters..."):
            try:
                lab_res = requests.post(f"{API_URL}/generate_creative", params={
                    "hook": lab_hook,
                    "age": age,
                    "platform": platform,
                    "industry": industry
                }, headers=get_auth_headers()).json()

                col_l1, col_l2 = st.columns(2)
                with col_l1:
                    st.subheader("🎬 Production Parameters")
                    st.write(f"**Cinematic Style:** {lab_res.get('CinematicStyle')}")
                    st.write(f"**Lighting:** {lab_res.get('Lighting')}")
                    st.write(f"**Composition:** {lab_res.get('Composition')}")
                    st.write(f"**Visual Metaphor:** {lab_res.get('VisualMetaphor')}")

                with col_l2:
                    st.subheader("🤖 AI Prompt (Midjourney/Flux)")
                    st.code(lab_res.get('AIPrompt'), language="text")
            except:
                st.error("Creative generation failed.")

with tab_batch:
    st.header("📊 Batch Creative Ranking")
    st.markdown("Upload up to 100 creatives to find the winner before you spend.")

    with st.expander("⚙️ Batch Audience Settings", expanded=True):
        b_age = st.selectbox("Batch Age", ["18-24", "25-34", "35-44", "45-54", "55+"], key="b_age")
        b_plat = st.selectbox("Batch Platform", ["Meta", "TikTok", "YouTube", "LinkedIn"], key="b_plat")
        b_ind = st.selectbox("Batch Industry", ["D2C", "SaaS", "Info Products"], key="b_ind")
        b_persona = st.text_area("Batch Synthetic Persona", key="b_persona")

    batch_files = st.file_uploader("Upload Creatives", type=["mp4", "wav", "mp3"], accept_multiple_files=True)

    if st.button("🏆 Start Batch Ranking", type="primary"):
        if batch_files:
            files_payload = [("files", (f.name, f.getvalue())) for f in batch_files]
            params = {
                "media_type": "video",
                "campaign_name": f"Batch_{int(time.time())}",
                "age": b_age,
                "platform": b_plat,
                "industry": b_ind,
                "persona": b_persona
            }
            with st.spinner("Processing Batch Analysis (High-Throughput Mode)..."):
                try:
                    res = requests.post(f"{API_URL}/analyze_batch", params=params, files=files_payload, headers=get_auth_headers())
                    if res.status_code == 200:
                        st.success(f"Batch started with {len(batch_files)} tasks.")
                        st.session_state.batch_task_ids = res.json()["task_ids"]
                    else:
                        st.error(f"Batch failed: {res.text}")
                except Exception as e:
                    st.error(f"Connection error: {e}")

    if "batch_task_ids" in st.session_state:
        st.divider()
        st.subheader("🏆 Winning Probability Leaderboard")

        leaderboard_data = []
        for t_id in st.session_state.batch_task_ids:
            try:
                r = requests.get(f"{API_URL}/results/{t_id}", headers=get_auth_headers()).json()
                if r["status"] == "completed":
                    leaderboard_data.append({
                        "Creative ID": t_id[:8],
                        "Win Prob %": r["data"]["winning_probability"],
                        "Scroll-Stop": np.mean(r["data"]["marketing_kpis"]["ScrollStopRate"]),
                        "Purchase Intent": np.mean(r["data"]["marketing_kpis"]["PurchaseIntent"])
                    })
            except:
                continue

        if leaderboard_data:
            ldf = pd.DataFrame(leaderboard_data).sort_values("Win Prob %", ascending=False)
            st.table(ldf)

            # 10x CSV Export
            csv = ldf.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Export Leaderboard (CSV)", data=csv, file_name="batch_ranking.csv", mime="text/csv")

            winner = ldf.iloc[0]
            st.balloons()
            st.success(f"🥇 **WINNER DETECTED:** Creative {winner['Creative ID']} is most likely to win the auction.")
        else:
            st.info("Analysis in progress... Refresh to see results.")

with tab2:
    st.header("⚔️ Creative Battle Royale")
    st.markdown("Compare two ad variants to see which one will win the auction.")

    col_v1, col_v2 = st.columns(2)

    with col_v1:
        st.subheader("Variant A")
        file_a = st.file_uploader("Upload A", type=["mp4", "wav", "mp3"], key="v_a")

    with col_v2:
        st.subheader("Variant B")
        file_b = st.file_uploader("Upload B", type=["mp4", "wav", "mp3"], key="v_b")

    if st.button("🏆 Determine Winner", type="primary"):
        if file_a and file_b:
            with st.spinner("Simulating Multi-Variate Response..."):
                try:
                    params = {"media_type": "video", "age": age, "platform": platform}
                    res_a = requests.post(f"{API_URL}/analyze", params=params, files={"file": file_a.getvalue()}, headers=get_auth_headers()).json()
                    res_b = requests.post(f"{API_URL}/analyze", params=params, files={"file": file_b.getvalue()}, headers=get_auth_headers()).json()

                    st.success(f"Battle Initialized: {res_a['task_id']} vs {res_b['task_id']}")
                    st.info("Check back in 30 seconds for the winner's report.")
                except:
                    st.error("Battle failed. Check API.")
        else:
            st.warning("Upload both variants.")

with tab3:
    st.header("🧠 Creative Optimization Strategy")
    if "active_results" in st.session_state:
        results_obj = st.session_state.active_results

        # AaaS: Try to parse agent report
        try:
            report = json.loads(results_obj.get("ai_advice", "{}"))
            st.subheader("🕵️ Neuro-Analyst Intelligence")
            st.info(report.get("neuro_intelligence"))

            st.subheader("🎨 Creative Strategist Directions")
            st.markdown(f'<div class="ai-card">{report.get("creative_strategy")}</div>', unsafe_allow_html=True)

            st.subheader("💰 Media Buyer Optimization")
            st.success(report.get("media_buying_plan"))
        except Exception as e:
            import json
            try:
                # Retry parsing if it's a string from the DB
                report = json.loads(results_obj.get("ai_advice", "{}"))
                st.subheader("🕵️ Neuro-Analyst Intelligence")
                st.info(report.get("neuro_intelligence"))

                st.subheader("🎨 Creative Strategist Directions")
                st.markdown(f'<div class="ai-card">{report.get("creative_strategy")}</div>', unsafe_allow_html=True)

                st.subheader("💰 Media Buyer Optimization")
                st.success(report.get("media_buying_plan"))
            except:
                st.markdown(f'<div class="ai-card">{results_obj.get("ai_advice", "Analyzing neuro-correlations...")}</div>', unsafe_allow_html=True)

        st.divider()
        st.subheader("💬 Ask Your Creative Strategist")
        if "chat" not in st.session_state: st.session_state.chat = []
        for m in st.session_state.chat:
            with st.chat_message(m["role"]): st.markdown(m["content"])

        if prompt := st.chat_input("How do I improve the Scroll-Stop rate?"):
            st.session_state.chat.append({"role": "user", "content": prompt})
            with st.chat_message("user"): st.markdown(prompt)
            with st.spinner("Gemini is interpreting..."):
                chat_res = requests.post(f"{API_URL}/chat/{results_obj['task_id']}", params={"query": prompt}, headers=get_auth_headers()).json()
                st.session_state.chat.append({"role": "assistant", "content": chat_res["response"]})
                with st.chat_message("assistant"): st.markdown(chat_res["response"])
    else:
        st.info("Run a prediction first to unlock creative strategy.")

with tab4:
    st.header("📉 Feedback Loop: Reality vs. Prediction")
    if "active_results" in st.session_state:
        res_obj = st.session_state.active_results

        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("1. Enter Real Performance")
            with st.form("market_results"):
                ctr = st.number_input("Real CTR (%)", min_value=0.0, max_value=100.0, step=0.1)
                cpa = st.number_input("Real CPA ($)", min_value=0.0, step=0.01)
                notes = st.text_area("Campaign Notes")
                submit = st.form_submit_button("Save Results")

                if submit:
                    payload = {"task_id": res_obj["task_id"], "ctr": ctr, "cpa": cpa, "notes": notes}
                    resp = requests.post(f"{API_URL}/submit_results", json=payload, headers=get_auth_headers())
                    if resp.status_code == 200:
                        st.success("Results saved! The system is learning.")
                    else:
                        st.error("Failed to save results.")

        with col_b:
            st.subheader("2. Performance Calibration")
            actuals = res_obj.get("marketing_actuals")
            if actuals and actuals.get("ctr"):
                predicted_ctr = np.mean(res_obj["data"]["marketing_kpis"]["ScrollStopRate"]) / 20 # Rough scaling
                diff = actuals["ctr"] - predicted_ctr

                st.metric("Prediction Variance (CTR)", f"{diff:+.2f}%")
                if abs(diff) < 0.5:
                    st.success("Prediction was HIGHLY ACCURATE.")
                else:
                    st.warning("Prediction vs Reality Gap detected. Gemini is analyzing...")
            else:
                st.info("Enter market data to see calibration.")
    else:
        st.info("Predict a creative first.")

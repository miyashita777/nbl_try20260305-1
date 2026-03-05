import streamlit as st
import os
from google import genai
from google.genai import types

# === Configuration & Setup ===
st.set_page_config(page_title="AI Travel Planner", page_icon="✈️", layout="centered")

# Initialize session state for tracking the current step and data
if "step" not in st.session_state:
    st.session_state.step = 0
if "user_inputs" not in st.session_state:
    st.session_state.user_inputs = {}
if "course_proposal" not in st.session_state:
    st.session_state.course_proposal = ""
if "action_plan" not in st.session_state:
    st.session_state.action_plan = ""
if "hotel_recommendation" not in st.session_state:
    st.session_state.hotel_recommendation = ""

# Sidebar for API Key
with st.sidebar:
    st.header("設定")
    api_key = st.text_input("Gemini API Key", type="password", help="ここにGoogle Gemini APIキーを入力してください。")
    if api_key:
        st.session_state.api_key = api_key
    else:
        st.warning("APIキーを入力してください。")

# Helper to call Gemini API
def call_gemini(prompt):
    if not api_key:
        st.error("APIキーが設定されていません。サイドバーから入力してください。")
        st.stop()
    
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return response.text
    except Exception as e:
        st.error(f"Gemini APIの呼び出し中にエラーが発生しました: {e}")
        st.stop()

# Helpers for step transitions
def next_step():
    st.session_state.step += 1

def prev_step():
    st.session_state.step -= 1

def reset_planner():
    st.session_state.step = 0
    st.session_state.user_inputs = {}
    st.session_state.course_proposal = ""
    st.session_state.action_plan = ""
    st.session_state.hotel_recommendation = ""

# Sidebar for common actions
with st.sidebar:
    st.markdown("---")
    if st.button("🏠 TOP（START）に戻る", use_container_width=True):
        reset_planner()
        st.rerun()


# === Main Application Logic ===
st.title("✈️ AI Travel Planner")

# STEP 0: Input Form
if st.session_state.step == 0:
    st.markdown("## Step 1: 旅行の条件を入力")
    
    with st.form("input_form"):
        budget = st.text_input("💰 予算 (例: 5万円、1000ドル)", value=st.session_state.user_inputs.get("budget", ""))
        departure = st.text_input("📍 出発地点 (例: 東京駅、大阪府、成田空港)", value=st.session_state.user_inputs.get("departure", ""))
        schedule = st.text_input("📅 日程 (例: 2泊3日、週末)", value=st.session_state.user_inputs.get("schedule", ""))
        purpose = st.text_area("🎯 目的 (行先、やりたいこと、得たい感情など。すべて埋めなくてもOK！)", value=st.session_state.user_inputs.get("purpose", ""), help="例：京都でのんびりしたい、温泉に入って癒やされたい、など")
        
        submitted = st.form_submit_button("最適なコースを作成する ✨")
        
    if submitted:
        if not budget and not departure and not schedule and not purpose:
            st.warning("少なくとも1つの項目を入力してください。")
        else:
            st.session_state.user_inputs = {
                "budget": budget,
                "departure": departure,
                "schedule": schedule,
                "purpose": purpose
            }
            
            with st.spinner("AIが最適なコースを考案中..."):
                prompt = f"""
                あなたは優秀な旅行プランナーです。以下の条件に基づいて、最適な旅行のコース（訪問先の概要やおおまかな流れ）を提案してください。
                
                【条件】
                - 予算: {budget if budget else '指定なし'}
                - 出発地点: {departure if departure else '指定なし'}
                - 日程: {schedule if schedule else '指定なし'}
                - 目的: {purpose if purpose else '指定なし'}
                
                出力形式は読みやすいマークダウンにしてください。
                まだ詳細な交通ルートや時刻表などは入れず、魅力的な旅行の「完成イメージ・コース概要」を提示してください。
                """
                result = call_gemini(prompt)
            
            if result:
                st.session_state.course_proposal = result
                st.session_state.step = 1
                st.rerun()

# STEP 1: Course Proposal
elif st.session_state.step == 1:
    st.markdown("## ステップ2：おすすめ旅行プランの紹介")
    st.markdown("---")
    st.markdown(st.session_state.course_proposal)
    st.markdown("---")
    
    st.write("このコースでよろしいですか？")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⬅️ 条件を入力し直す (Back)", use_container_width=True):
            st.session_state.step = 0
            st.rerun()
            
    with col2:
        if st.button("✅ このコースで具体的なプランを作成します (OK)", use_container_width=True, type="primary"):
            st.session_state.step = 2
            st.rerun()

# STEP 2: Detailed Action Plan & Route
elif st.session_state.step == 2:
    st.markdown("## ステップ3：旅の詳細スケジュール")
    
    # PDF印刷用ボタンと、Streamlitの要素を強制的に印刷対象にするCSSをセット
    print_html = """
    <style>
        @media print {
            body * {
                visibility: hidden;
            }
            #root > div:nth-child(1) > div > div > div > div > section > div > div {
                visibility: visible;
                position: absolute;
                left: 0;
                top: 0;
                width: 100% !important;
            }
            .stButton {
                display: none !important;
            }
        }
    </style>
    <div style="text-align: right; margin-bottom: 10px;">
        <button onclick="window.print()" style="padding: 10px 20px; background-color: #4CAF50; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold;">
            📄 PDFとして保存（印刷）
        </button>
    </div>
    """
    st.components.v1.html(print_html, height=45)

    # Generate action plan if not already generated
    if not st.session_state.action_plan:
        with st.spinner("AIが詳細な行動プランと交通ルートを作成中..."):
            prompt = f"""
            あなたは優秀な旅行プランナーおよびツアーコンダクターです。先ほど提案した以下のコース概要に基づいて、
            旅行者が当日スムーズに行動できるレベルのスケジュール表（旅のしおり）を作成してください。
            
            【厳守事項】
            1. **必ず以下の3列のMarkdownテーブル（表）**で出力すること。
            | 時間 | 場所 | 行動・ポイント |
            | :--- | :--- | :--- |
            | 09:00 | 東京駅 | 新幹線で出発 |
            2. テーブルの「時間」「場所」「行動・ポイント」という見出し行（ヘッダー行）にコメントや注釈を追加してはならない。列数は必ず3列にすること。
            3. スケジュールは分刻み（例: 10:05~10:15 休憩）にせず、30分〜1時間単位の目安で、簡潔にすること。
            4. 行動説明は細かすぎず、要点だけを短く記述すること。
            
            【旅行の条件】
            - 出発地点: {st.session_state.user_inputs.get('departure', '指定なし')}
            - 予算: {st.session_state.user_inputs.get('budget', '')}
            - 日程: {st.session_state.user_inputs.get('schedule', '')}
            - 目的: {st.session_state.user_inputs.get('purpose', '')}
            
            【コース概要】
            {st.session_state.course_proposal}
            """
            result = call_gemini(prompt)
            if result:
                st.session_state.action_plan = result
                st.rerun()
                
    st.markdown("---")
    st.markdown(st.session_state.action_plan)
    st.markdown("---")
    
    st.write("このプランでよろしいですか？（次はおすすめのホテル予約サイトをご案内します）")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⬅️ コース提案に戻る (Back)", use_container_width=True):
            # Reset the generated plan so it can be regenerated if we go back and forward again
            st.session_state.action_plan = ""
            st.session_state.step = 1
            st.rerun()
            
    with col2:
        if st.button("✅ おすすめのホテル予約サイトを見る (OK)", use_container_width=True, type="primary"):
            st.session_state.step = 3
            st.rerun()

# STEP 3: Hotel Recommendation
elif st.session_state.step == 3:
    st.markdown("## ステップ4：ぴったりのホテル予約サイト")
    
    # Generate hotel recommendation if not already generated
    if not st.session_state.hotel_recommendation:
        with st.spinner("AIがおすすめの宿泊予約サイトを検索中..."):
            prompt = f"""
            旅行プランが確定しました。これまでの旅行プランに基づき、
            今回の旅行（行き先、予算、目的などから判断）に最も適している・おすすめのホテル予約サイトを**3つ程度**紹介し、
            なぜそのサイトがこの旅行におすすめなのか理由を添えて解説してください。
            文字化けや不自然な日本語を含まないよう、自然で正確な日本語で出力してください。
            
            【厳守事項】
            1. 各予約サイトの名称部分は、Markdownの「### （見出し3）」を使用して、大きく目立つように表示してください。
            2. 各予約サイトの紹介箇所には、必ずそのサイトの公式トップページへのリンク（例: [じゃらんnet](https://www.jalan.net/)）を付けてください。
            
            【旅行の条件】
            - 予算: {st.session_state.user_inputs.get('budget', '')}
            - 日程: {st.session_state.user_inputs.get('schedule', '')}
            - 目的: {st.session_state.user_inputs.get('purpose', '')}
            """
            result = call_gemini(prompt)
            if result:
                st.session_state.hotel_recommendation = result
                st.rerun()

    st.markdown("---")
    st.markdown(st.session_state.hotel_recommendation)
    st.markdown("---")
    
    st.write("旅行の計画は以上です！素敵な旅行にしてくださいね 👋")
    
    # Update buttons on Step 4
    if st.button("⬅️ 計画・ルート選択に戻る", use_container_width=True):
        st.session_state.hotel_recommendation = ""
        st.session_state.step = 2
        st.rerun()
python -m streamlit run travel_planner_app.py

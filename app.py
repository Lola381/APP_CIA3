import streamlit as st
import pandas as pd
import plotly.express as px
import re
from datetime import datetime, timedelta
import time

# --- SETTINGS & CONFIGURATION ---
st.set_page_config(
    page_title="CHRIST Univ Feedback",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium Custom CSS for CHRIST University theme (Deep Blue, Gold, and clean White)
st.markdown("""
<style>
    /* Global Font adjustments */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
    html, body, [class*="css"]  {
        font-family: 'Inter', sans-serif;
    }

    /* Main Headers */
    .main-header {
        color: #0A3254; /* Deep Blue */
        text-align: center;
        font-weight: 800;
        font-size: 3.5rem;
        margin-bottom: -10px;
        letter-spacing: -1px;
    }
    .sub-header {
        color: #D4AF37; /* Gold */
        text-align: center;
        font-weight: 600;
        font-size: 1.4rem;
        margin-bottom: 2.5rem;
        text-transform: uppercase;
        letter-spacing: 1.5px;
    }

    /* Primary Buttons */
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #0A3254 0%, #15588f 100%);
        color: white;
        font-weight: 600;
        border-radius: 8px;
        border: none;
        padding: 0.6rem 1.5rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 4px 6px rgba(10, 50, 84, 0.2);
        width: 100%;
    }
    div.stButton > button:first-child:hover {
        background: linear-gradient(135deg, #15588f 0%, #0A3254 100%);
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(10, 50, 84, 0.3);
        color: white;
    }

    /* Secondary / Sidebar Buttons (Reset & Export) */
    .sidebar-btn > div.stButton > button {
        background: transparent;
        color: #0A3254;
        border: 1px solid #0A3254;
    }
    .sidebar-btn > div.stButton > button:hover {
        background: #0A3254;
        color: white;
    }

    /* Stat Cards */
    .stat-card {
        background: white;
        padding: 25px 20px;
        border-radius: 12px;
        text-align: center;
        box-shadow: 0 10px 15px -3px rgba(0,0,0,0.05), 0 4px 6px -2px rgba(0,0,0,0.025);
        border-bottom: 4px solid #D4AF37;
        transition: transform 0.2s ease;
    }
    .stat-card:hover {
        transform: translateY(-5px);
    }
    .stat-title {
        color: #64748b;
        font-size: 0.95rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 8px;
    }
    .stat-value {
        color: #0A3254;
        font-size: 2.5rem;
        font-weight: 800;
        line-height: 1.2;
    }

    /* Tabs Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
        border-bottom: 2px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: transparent;
        border-radius: 4px 4px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
        color: #64748b;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        color: #0A3254 !important;
        border-bottom: 3px solid #D4AF37;
    }

    /* Expander UI */
    .streamlit-expanderHeader {
        font-weight: 600;
        color: #0A3254;
    }
    
    /* Toast */
    [data-testid="stToast"] {
        background-color: #0A3254;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# --- NLP DICTIONARIES ---
DEPARTMENTS = {
    'Cafeteria': ['food', 'canteen', 'cafeteria', 'meal', 'lunch', 'snack', 'beverage', 'coffee', 'water'],
    'IT/Wi-Fi': ['wifi', 'internet', 'network', 'connection', 'speed', 'router', 'kp', 'portal', 'moodle', 'login'],
    'Library': ['library', 'books', 'knowledge center', 'reading room', 'journal', 'librarian', 'quiet', 'bookshelf'],
    'Academics': ['faculty', 'teacher', 'class', 'course', 'syllabus', 'exam', 'professor', 'lecture', 'assignment', 'cia'],
    'Infrastructure': ['classroom', 'washroom', 'parking', 'lab', 'building', 'auditorium', 'lift', 'elevator', 'ac', 'projector']
}

POSITIVE_WORDS = ['good', 'great', 'awesome', 'excellent', 'amazing', 'perfect', 'clean', 'fast', 'helpful', 'love', 'nice', 'stable', 'tasty', 'fantastic', 'brilliant', 'smooth']
NEGATIVE_WORDS = ['bad', 'terrible', 'poor', 'slow', 'dirty', 'rude', 'unhelpful', 'hate', 'worst', 'awful', 'unstable', 'cold', 'boring', 'unhygienic', 'broken', 'issue']

# --- HELPER FUNCTIONS ---
def get_department(text):
    text_lower = text.lower()
    for dept, keywords in DEPARTMENTS.items():
        if any(re.search(r'\b' + kw + r'\b', text_lower) for kw in keywords):
            return dept
    return 'General/Other'

def analyze_sentiment(text):
    text_lower = text.lower()
    words = re.findall(r'\b\w+\b', text_lower)
    
    pos_count = sum(1 for w in words if w in POSITIVE_WORDS)
    neg_count = sum(1 for w in words if w in NEGATIVE_WORDS)
    
    if pos_count > neg_count:
        return 'Positive', pos_count - neg_count
    elif neg_count > pos_count:
        return 'Negative', neg_count - pos_count
    else:
        return 'Neutral', 0

# --- PERSISTENT DATA STORAGE ---
DATA_FILE = "feedback_data.csv"

def load_data():
    try:
        return pd.read_csv(DATA_FILE)
    except FileNotFoundError:
        return pd.DataFrame(columns=['Date', 'Feedback', 'Department', 'Sentiment', 'Score'])

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

if 'feedback_data' not in st.session_state:
    st.session_state.feedback_data = load_data()

# --- SIDEBAR: CONTROLS & FILTERS ---
with st.sidebar:
    st.markdown("<h2 style='color:#0A3254;'>Analytics Panel</h2>", unsafe_allow_html=True)
    
    st.markdown("### Filters")
    dept_filter = st.multiselect("Filter by Department", options=list(DEPARTMENTS.keys()) + ['General/Other'], default=[])
    sentiment_filter = st.multiselect("Filter by Sentiment", options=['Positive', 'Neutral', 'Negative'], default=[])
    
    st.markdown("---")
    st.markdown("### Live Feed")
    # Show last 3 feedbacks
    recent_feedbacks = st.session_state.feedback_data.tail(3).iloc[::-1]
    for _, row in recent_feedbacks.iterrows():
        color = "green" if row['Sentiment'] == 'Positive' else "red" if row['Sentiment'] == 'Negative' else "gray"
        st.markdown(f"**{row['Department']}** <br> <span style='color:{color}; font-size: 0.8em;'>{row['Sentiment']} ({row['Date'][5:16]})</span> <br> <i>\"{row['Feedback'][:40]}...\"</i>", unsafe_allow_html=True)
        st.markdown("<hr style='margin: 8px 0'>", unsafe_allow_html=True)

    st.markdown("### Data Options")
    
    # Download CSV
    csv_data = st.session_state.feedback_data.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="Export Data (CSV)",
        data=csv_data,
        file_name='campus_feedback.csv',
        mime='text/csv',
        use_container_width=True
    )
    
    st.markdown("<div class='sidebar-btn'>", unsafe_allow_html=True)
    if st.button("Reset All Data", use_container_width=True):
        empty_df = pd.DataFrame(columns=['Date', 'Feedback', 'Department', 'Sentiment', 'Score'])
        st.session_state.feedback_data = empty_df
        save_data(empty_df) # Make sure it resets the file on disk too
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# --- MAIN APP LAYOUT ---
st.markdown("<h1 class='main-header'>CHRIST University</h1>", unsafe_allow_html=True)
st.markdown("<h3 class='sub-header'>Smart Student Feedback AI</h3>", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["Submit Feedback", "AI Dashboard"])

# -- TAB 1: SUBMIT FEEDBACK --
with tab1:
    st.markdown("### Share your Campus Experience")
    st.markdown("Our NLP-powered engine automatically analyzes your input for sentiment and department tagging.")
    
    with st.container():
        with st.form("feedback_form", clear_on_submit=True):
            user_feedback = st.text_area("What's on your mind?", height=160, 
                                         placeholder="E.g., The campus Wi-Fi has been really fast and reliable today!")
            
            c1, c2, c3 = st.columns([1,1,1])
            with c2:
                submit_button = st.form_submit_button("Launch AI Analyzer")
            
            if submit_button:
                if user_feedback.strip() == "":
                    st.error("Text cannot be empty. Please share your thoughts!")
                else:
                    with st.spinner("Analyzing semantics and sentiment..."):
                        time.sleep(1.2) # Simulate processing for premium feel
                        category = get_department(user_feedback)
                        sentiment, score = analyze_sentiment(user_feedback)
                        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        new_row = pd.DataFrame([{
                            'Date': current_time,
                            'Feedback': user_feedback,
                            'Department': category,
                            'Sentiment': sentiment,
                            'Score': score
                        }])
                        st.session_state.feedback_data = pd.concat([st.session_state.feedback_data, new_row], ignore_index=True)
                        save_data(st.session_state.feedback_data) # Save to disk permanently
                        
                        st.success(f"Log Accepted! AI classified this under **{category}** with a **{sentiment}** sentiment.")


# -- TAB 2: DASHBOARD --
with tab2:
    if len(st.session_state.feedback_data) == 0:
        st.info("No feedback data available. Please submit some feedback or refresh the app.")
    else:
        df = st.session_state.feedback_data.copy()
        
        # Apply Sidebar Filters
        if dept_filter:
            df = df[df['Department'].isin(dept_filter)]
        if sentiment_filter:
            df = df[df['Sentiment'].isin(sentiment_filter)]
            
        if len(df) == 0:
            st.info("No feedback data matches the current filters.")
        else:
            # 1. Top Level Metrics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f'''
                <div class='stat-card'>
                    <div class='stat-title'>Total Entries</div>
                    <div class='stat-value'>{len(df)}</div>
                </div>
                ''', unsafe_allow_html=True)
            with col2:
                pos_ratio = int((len(df[df['Sentiment'] == 'Positive']) / len(df)) * 100) if len(df) > 0 else 0
                color = "#27ae60" if pos_ratio >= 50 else "#e74c3c"
                st.markdown(f'''
                <div class='stat-card'>
                    <div class='stat-title'>Campus Positivity</div>
                    <div class='stat-value' style='color:{color}'>{pos_ratio}%</div>
                </div>
                ''', unsafe_allow_html=True)
            with col3:
                top_dept = df['Department'].mode()[0] if not df.empty else "N/A"
                st.markdown(f'''
                <div class='stat-card'>
                    <div class='stat-title'>Top Trending Issue</div>
                    <div class='stat-value' style='font-size:1.8rem; line-height:1.6;'>{top_dept}</div>
                </div>
                ''', unsafe_allow_html=True)
                
            st.markdown("<br><hr>", unsafe_allow_html=True)
            
            # 2. Charts Row 1
            st.markdown("### Intelligence Overview")
            fig_col1, fig_col2 = st.columns(2)
            
            with fig_col1:
                # Enhanced Pie Chart
                dept_counts = df['Department'].value_counts().reset_index()
                dept_counts.columns = ['Department', 'Count']
                fig1 = px.pie(dept_counts, values='Count', names='Department', 
                              title='Department Mentions Share', hole=0.4,
                              color_discrete_sequence=px.colors.qualitative.Pastel)
                fig1.update_traces(textposition='inside', textinfo='percent+label', 
                                   marker=dict(line=dict(color='#ffffff', width=2)))
                fig1.update_layout(margin=dict(t=40, b=0, l=0, r=0), font_family="Inter", title_font_family="Inter")
                st.plotly_chart(fig1, use_container_width=True)
                
            with fig_col2:
                # Polished Bar Chart
                sentiment_dept = df.groupby(['Department', 'Sentiment']).size().reset_index(name='Count')
                fig2 = px.bar(sentiment_dept, x='Department', y='Count', color='Sentiment', 
                              title='Sentiment Depth per Department',
                              color_discrete_map={'Positive': '#2ecc71', 'Neutral': '#95a5a6', 'Negative': '#e74c3c'},
                              text_auto=True, barmode='group')
                fig2.update_layout(margin=dict(t=40, b=0, l=0, r=0), plot_bgcolor='rgba(0,0,0,0)', font_family="Inter")
                st.plotly_chart(fig2, use_container_width=True)
    
            st.markdown("<br>", unsafe_allow_html=True)
    
            # 3. Time Series Chart
            st.markdown("### Sentiment Trend Over Time")
            df['Date_Only'] = pd.to_datetime(df['Date']).dt.date
            trend_df = df.groupby('Date_Only')['Score'].mean().reset_index()
            
            if len(trend_df) > 1:
                fig3 = px.line(trend_df, x='Date_Only', y='Score', 
                               title="Average Positivity Score Over Days", markers=True)
                fig3.update_traces(line_color="#0A3254", line_width=3, marker=dict(size=8, color="#D4AF37"))
                fig3.update_layout(plot_bgcolor='rgba(0,0,0,0)', xaxis_title="", yaxis_title="Net Score", font_family="Inter")
                st.plotly_chart(fig3, use_container_width=True)
            else:
                st.info("Not enough temporal data yet to show a time trend. Submit more feedback on different days!")
                
            # 4. Raw Data Table
            st.markdown("<br>", unsafe_allow_html=True)
            with st.expander("View Raw NLP Pipeline Database"):
                styled_df = df.sort_values(by="Date", ascending=False).drop(columns=['Date_Only'], errors='ignore')
                st.dataframe(styled_df, use_container_width=True, height=250)



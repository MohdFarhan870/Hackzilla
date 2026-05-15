import streamlit as st
import pandas as pd
import json
import os
import random
import time
import uuid
import io
import numpy as np
from PIL import Image
from ai_matcher import LearnLoopAIAssessor, LearnLoopAutoTutor
from streamlit_drawable_canvas import st_canvas
st.set_page_config(page_title="LearnLoop Ecosystem", layout="wide")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "role" not in st.session_state:
    st.session_state.role = None 
if "credits" not in st.session_state:
    st.session_state.credits = 10
if "chat_logs" not in st.session_state:
    st.session_state.chat_logs = {}
if "completed_qs" not in st.session_state:
    st.session_state.completed_qs = []
if "test_scores" not in st.session_state:
    st.session_state.test_scores = [] 
if "auto_tutor_response" not in st.session_state:
    st.session_state.auto_tutor_response = None

st.markdown("""
    <style>
    .chat-user { background-color: #2b313e; padding: 10px; border-radius: 10px; margin-bottom: 10px; }
    .chat-ai-good { background-color: #1e3d59; padding: 10px; border-radius: 10px; margin-bottom: 10px; border-left: 4px solid #28a745; }
    .chat-ai-bad { background-color: #4a1c1c; padding: 10px; border-radius: 10px; margin-bottom: 10px; border-left: 4px solid #dc3545; }
    .login-box { max-width: 400px; margin: 0 auto; padding: 30px; border-radius: 10px; background-color: #1e1e1e; border: 1px solid #333; text-align: center; }
    .auto-tutor { background-color: #1a1a2e; padding: 20px; border-radius: 10px; border-left: 5px solid #e94560; margin-top: 20px;}
    div[data-testid="stColorPicker"] label + div { border: 3px solid red !important; border-radius: 8px; padding: 2px; }
    
    /* RADIO BUTTON FIX: Hide the circles to make them look like tabs */
    div[role="radiogroup"] > label > div:first-child { display: none; }
    </style>
""", unsafe_allow_html=True)

QUESTIONS_DB = "questions.json"
QUERIES_DB = "student_queries.json"

def init_dbs():
    if not os.path.exists(QUESTIONS_DB):
        core_qa = [
            {"subject": "C++", "topic": "What is a pointer?", "ref": "A variable that stores the memory address of another variable.", "bounty": 5},
            {"subject": "C++", "topic": "What is recursion?", "ref": "When a function calls itself repeatedly until it reaches a base case.", "bounty": 6},
            {"subject": "Mathematics", "topic": "Explain the chain rule.", "ref": "Used to find the derivative of a composite function by multiplying outer and inner derivatives.", "bounty": 5},
            {"subject": "Trigonometry", "topic": "What is the Pythagorean theorem?", "ref": "The square of the hypotenuse equals the sum of squares of the other two sides.", "bounty": 4}
        ]
        db = []
        levels = ["Concept Check:", "Mid-term Review:", "Finals Prep:", "Quick Quiz:"]
        for i in range(100):
            base = core_qa[i % len(core_qa)]
            q = {"id": i + 1, "subject": base["subject"], "base_topic": base["topic"], "topic": f"{random.choice(levels)} {base['topic']}", "ref": base["ref"], "bounty": base["bounty"]}
            db.append(q)
        with open(QUESTIONS_DB, "w") as f:
            json.dump(db, f)

    if not os.path.exists(QUERIES_DB):
        with open(QUERIES_DB, "w") as f:
            json.dump([], f)

def load_queries():
    if not os.path.exists(QUERIES_DB): return []
    with open(QUERIES_DB, "r") as f:
        return json.load(f)

def save_query(query_data):
    queries = load_queries()
    queries.append(query_data)
    with open(QUERIES_DB, "w") as f:
        json.dump(queries, f)

def update_query(query_id, answer_text):
    queries = load_queries()
    for q in queries:
        if q["id"] == query_id:
            q["answered"] = True
            q["answer"] = answer_text
            break
    with open(QUERIES_DB, "w") as f:
        json.dump(queries, f)

init_dbs()

@st.cache_resource
def load_models():
    return LearnLoopAIAssessor(), LearnLoopAutoTutor()

ai_bot, auto_tutor = load_models()

if not st.session_state.logged_in:
    st.markdown("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("<div class='login-box'>", unsafe_allow_html=True)
        st.title("LearnLoop Ecosystem")
        st.write("Learn. Teach. Grow Together.")
        
        login_type = st.radio("Select Portal:", ["Student Portal", "Teacher Portal"], horizontal=True)
        st.divider()
        
        if login_type == "Student Portal":
            phone = st.text_input("Enter Mobile Number", placeholder="+1 (555) 000-0000")
            otp_code = st.text_input("Enter 4-Digit OTP", type="password", help="Demo: Type 1234")
            if st.button("Login as Student", use_container_width=True):
                if otp_code == "1234":
                    st.session_state.logged_in = True
                    st.session_state.role = "student"
                    st.rerun()
                else:
                    st.error("Invalid OTP. Try 1234.")
                    
        else:
            teacher_id = st.text_input("Teacher ID", placeholder="e.g., professor_smith")
            teacher_pass = st.text_input("Password", type="password", help="Demo: Type admin123")
            if st.button("Login as Teacher", use_container_width=True):
                if teacher_pass == "admin123":
                    st.session_state.logged_in = True
                    st.session_state.role = "teacher"
                    st.rerun()
                else:
                    st.error("Invalid Password. Try admin123.")
                    
        st.markdown("</div>", unsafe_allow_html=True)
else:
    st.title(f"LearnLoop {'Student' if st.session_state.role == 'student' else 'Teacher'} Portal")
    
    st.sidebar.title("Your Profile")
    if st.session_state.role == "student":
        st.sidebar.metric("Knowledge Credits", f"{st.session_state.credits} KC")
    else:
        st.sidebar.success("Logged in as Educator")
        
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.role = None
        st.rerun()
    if st.session_state.role == "student":
        
        menu = st.radio("Navigation:", ["🙋‍♂️ Request Help & Doubts", "📝 Take Test", "🔴 Live Session Room"], horizontal=True)
        st.divider()

        if menu == "🙋‍♂️ Request Help & Doubts":
            st.header("Ask the Community")
            
            st.subheader("1. Post a Structured Tutor Request")
            with st.form("tutor_request_form"):
                req_subj = st.selectbox("Subject", ["C++", "Mathematics", "Trigonometry"])
                req_topic = st.text_input("Topic", placeholder="e.g., Memory Allocation")
                req_lang = st.selectbox("Language", ["English", "Spanish", "Hindi"])
                if st.form_submit_button("Post Request to Board"):
                    new_q = {"id": str(uuid.uuid4())[:8], "type": "tutor_request", "subject": req_subj, "topic": req_topic, "lang": req_lang, "answered": False, "answer": ""}
                    save_query(new_q)
                    st.success("Tutor request posted successfully to the community board!")

            st.divider()

            st.subheader("2. Ask a Specific Doubt")
            doubt_subj = st.selectbox("Doubt Subject", ["C++", "Mathematics", "Trigonometry"], key="d_subj")
            doubt_text = st.text_area("What is your question?", placeholder="Type your full question here...")
            
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("Post Doubt to Teachers", use_container_width=True):
                    if doubt_text:
                        new_q = {"id": str(uuid.uuid4())[:8], "type": "doubt", "subject": doubt_subj, "topic": doubt_text[:30]+"...", "details": doubt_text, "answered": False, "answer": ""}
                        save_query(new_q)
                        st.success("Doubt posted to the Teacher's Queue!")
            with col_b:
                if st.button("Ask AI Auto-Tutor Instead", type="primary", use_container_width=True):
                    if doubt_text:
                        with st.spinner("AI is analyzing your doubt..."):
                            st.session_state.auto_tutor_response = auto_tutor.generate_response(doubt_subj, doubt_text)
            
            if st.session_state.auto_tutor_response:
                st.markdown(f"<div class='auto-tutor'>{st.session_state.auto_tutor_response}</div>", unsafe_allow_html=True)
                
            st.divider()
            st.subheader("Your Answered Queries")
            all_q = load_queries()
            answered_q = [q for q in all_q if q["answered"]]
            if not answered_q:
                st.caption("No answers yet. Check back soon!")
            for q in answered_q:
                with st.expander(f"Answered: {q['topic']} ({q['subject']})"):
                    st.markdown(f"**Teacher/AI Response:**\n\n{q['answer']}")

        elif menu == "📝 Take Test":
            st.header("Peer Verification Test")
            
            if "test_questions" not in st.session_state:
                with open(QUESTIONS_DB, "r") as f:
                    all_questions = json.load(f)
                seen = set()
                st.session_state.test_questions = [q for q in all_questions if not (q["base_topic"] in seen or seen.add(q["base_topic"]))][:10]

            if len(st.session_state.completed_qs) == 10:
                avg_score = sum(st.session_state.test_scores) / 10.0
                if avg_score >= 5.0:
                    st.success(f"🎉 TEST PASSED! Average Score: {avg_score:.1f} / 10")
                else:
                    st.error(f"❌ TEST FAILED. Average Score: {avg_score:.1f} / 10. You need >= 5.0 to pass.")
            else:
                st.write(f"Answer all 10 questions. Current average: {sum(st.session_state.test_scores)/(len(st.session_state.test_scores) or 1):.1f}/10")

            for q in st.session_state.test_questions:
                qid = q['id']
                with st.expander(f"Q{qid}: {q['topic']}"):
                    if qid in st.session_state.chat_logs:
                        for msg in st.session_state.chat_logs[qid]:
                            cls = "chat-user" if msg['role'] == 'user' else "chat-ai-good" if '10' in msg['text'] else "chat-ai-bad"
                            st.markdown(f"<div class='{cls}'>**{msg['role'].upper()}:** {msg['text']}</div>", unsafe_allow_html=True)

                    if qid not in st.session_state.completed_qs:
                        with st.form(f"form_{qid}"):
                            answer = st.text_area("Your Explanation:", key=f"ans_{qid}")
                            if st.form_submit_button("Submit to AI Grader"):
                                if answer:
                                    if qid not in st.session_state.chat_logs:
                                        st.session_state.chat_logs[qid] = []
                                    st.session_state.chat_logs[qid].append({"role": "user", "text": answer})
                                    
                                    score, ai_feedback = ai_bot.evaluate(answer, q['ref'])
                                    st.session_state.test_scores.append(score)
                                    
                                    st.session_state.chat_logs[qid].append({"role": "ai", "text": ai_feedback})
                                    st.session_state.chat_logs[qid].append({"role": "ai", "text": f"📚 Reference Answer: {q['ref']}"})
                                    
                                    st.session_state.completed_qs.append(qid)
                                    st.rerun()

        elif menu == "🔴 Live Session Room":
            st.header("🔴 Live Learning Session")

            st.subheader("Recommended Demo Lectures")
            vid1, vid2, vid3 = st.columns(3)
            with vid1:
                st.video("https://www.youtube.com/watch?v=vLnPwxZdW4Y") 
            with vid2:
                st.video("https://www.youtube.com/watch?v=WUvTyaaNkzM") 
            with vid3:
                st.video("https://www.youtube.com/watch?v=jCN_CsDZql0")

            st.divider()

            st.subheader("Interactive Whiteboard")
            
            if st.checkbox("🖌️ Open Whiteboard", key="toggle_student_board"):
                t_col1, t_col2 = st.columns([2, 1])
                with t_col1:
                    stroke_width_s = st.slider("Pen Width", 1, 10, 2, key="sw_student")
                with t_col2:
                    stroke_color_s = st.color_picker("Color", "#000000", key="sc_student")
                
                canvas_result_student = st_canvas(
                    fill_color="rgba(255, 165, 0, 0.3)", 
                    stroke_width=stroke_width_s, 
                    stroke_color=stroke_color_s, 
                    background_color="#ffffff", 
                    height=250, 
                    width=250, 
                    drawing_mode="freedraw", 
                    key="student_compact_canvas"
                )

                if canvas_result_student is not None and canvas_result_student.image_data is not None:
                    img_data = canvas_result_student.image_data
                    if isinstance(img_data, np.ndarray) and img_data.size > 0:
                        try:
                            img = Image.fromarray(img_data.astype('uint8'), 'RGBA')
                            buf = io.BytesIO()
                            img.save(buf, format="PNG")
                            st.download_button(
                                label="📥 Download Whiteboard Image",
                                data=buf.getvalue(),
                                file_name="LearnLoop_StudentBoard.png",
                                mime="image/png",
                                key="student_dl"
                            )
                        except Exception:
                            st.caption("Draw something to enable download.")
            else:
                st.caption("👈 Check the box to load your 250x250 drawing canvas.")


    elif st.session_state.role == "teacher":
        
        menu = st.radio("Navigation:", ["👨‍🏫 Manage Student Queries", "🔴 Host Live Session"], horizontal=True)
        st.divider()

        if menu == "👨‍🏫 Manage Student Queries":
            st.header("Community Question Board")
            queries = load_queries()
            open_queries = [q for q in queries if not q["answered"]]
            
            if not open_queries:
                st.success("🎉 Inbox Zero! All student queries have been resolved.")
                
            for q in open_queries:
                with st.expander(f"Unanswered {q['type'].upper()} | {q['subject']}: {q['topic']}"):
                    if q['type'] == 'doubt':
                        st.write(f"**Full Details:** {q['details']}")
                    elif q['type'] == 'tutor_request':
                        st.write(f"**Requesting Tutor in:** {q['lang']}")
                    
                    ai_draft_key = f"draft_{q['id']}"
                    if st.button("🪄 Draft Answer with AI", key=f"btn_ai_{q['id']}"):
                        with st.spinner("Generating draft..."):
                            draft = auto_tutor.generate_response(q['subject'], q.get('details', q['topic']))
                            st.session_state[ai_draft_key] = draft
                            
                    with st.form(f"answer_form_{q['id']}"):
                        default_ans = st.session_state.get(ai_draft_key, "")
                        final_answer = st.text_area("Your Answer to the Student:", value=default_ans, height=150)
                        if st.form_submit_button("Submit Resolution"):
                            if final_answer:
                                update_query(q['id'], final_answer)
                                st.success("Answer sent to student!")
                                st.rerun()
                            else:
                                st.error("Answer cannot be empty.")

        elif menu == "🔴 Host Live Session":
            st.header("🔴 Live Teaching Session")

            st.subheader("Interactive Whiteboard")
            
            if st.checkbox("🖌️ Open Whiteboard", key="toggle_teacher_board"):
                t_col1, t_col2 = st.columns([2, 1])
                with t_col1:
                    stroke_width_t = st.slider("Pen Width", 1, 10, 2, key="sw_teacher")
                with t_col2:
                    stroke_color_t = st.color_picker("Color", "#000000", key="sc_teacher")
                
                canvas_result_teacher = st_canvas(
                    fill_color="rgba(255, 165, 0, 0.3)", 
                    stroke_width=stroke_width_t, 
                    stroke_color=stroke_color_t, 
                    background_color="#ffffff", 
                    height=250, 
                    width=250, 
                    drawing_mode="freedraw", 
                    key="teacher_compact_canvas"
                )

                if canvas_result_teacher is not None and canvas_result_teacher.image_data is not None:
                    img_data = canvas_result_teacher.image_data
                    if isinstance(img_data, np.ndarray) and img_data.size > 0:
                        try:
                            img = Image.fromarray(img_data.astype('uint8'), 'RGBA')
                            buf = io.BytesIO()
                            img.save(buf, format="PNG")
                            st.download_button(
                                label="📥 Download Whiteboard Image",
                                data=buf.getvalue(),
                                file_name="LearnLoop_TeacherBoard.png",
                                mime="image/png",
                                key="teacher_dl"
                            )
                        except Exception:
                            st.caption("Draw something to enable download.")
            else:
                st.caption("👈 Check the box to load your 250x250 drawing canvas.")
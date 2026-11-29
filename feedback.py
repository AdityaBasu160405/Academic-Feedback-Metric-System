import sqlite3
import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# 1. PAGE CONFIG & CUSTOM STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="CHRIST University | Academic Feedback Portal",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(90deg, #002147 0%, #004080 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 1.5rem;
        border-left: 6px solid #D4AF37;
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.8rem;
        color: #FFFFFF;
    }
    .main-header p {
        margin: 0.3rem 0 0 0;
        color: #E0E0E0;
        font-size: 0.95rem;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. DATABASE LAYER (SQLite DB-API)
# ---------------------------------------------------------
DB_FILE = "christ_feedback.db"

def get_connection():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reviewer_role TEXT NOT NULL,
            reviewer_name TEXT NOT NULL,
            target_name TEXT NOT NULL,
            department TEXT NOT NULL,
            subject TEXT NOT NULL,
            metric_1 REAL NOT NULL,
            metric_2 REAL NOT NULL,
            metric_3 REAL NOT NULL,
            comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    # Seed realistic initial data if table is empty
    cur.execute("SELECT COUNT(*) FROM feedback")
    if cur.fetchone()[0] == 0:
        seed_data = [
            ("Student", "Rahul Sharma", "Dr. Ananya Nair", "Computer Science", "Data Structures", 4.8, 4.6, 4.9, "Clear explanations and great lab sessions."),
            ("Student", "Sneha Menon", "Dr. Ananya Nair", "Computer Science", "Data Structures", 4.5, 4.7, 4.6, "Very approachable during office hours."),
            ("Student", "Karthik R", "Prof. Rajesh Verma", "Computer Science", "DBMS", 4.2, 4.0, 4.4, "SQL optimization examples were super helpful."),
            ("Student", "Divya Krishnan", "Dr. Meera Iyer", "Data Science", "Python Analytics", 4.9, 4.8, 4.7, "Hands-on datasets made concepts easy to grasp."),
            ("Student", "Arjun Das", "Prof. Thomas Mathew", "Commerce", "Financial Accounting", 3.9, 4.1, 4.0, "Good pace, could use more case studies."),
            ("Teacher", "Dr. Ananya Nair", "26MCA_Batch_A", "Computer Science", "Data Structures", 4.4, 4.6, 4.5, "Active participation and timely CIA submissions."),
            ("Teacher", "Prof. Rajesh Verma", "26MCA_Batch_A", "Computer Science", "DBMS", 4.1, 3.9, 4.2, "Strong lab performance; attendance can improve."),
            ("Teacher", "Dr. Meera Iyer", "26MDS_Batch_B", "Data Science", "Python Analytics", 4.7, 4.8, 4.6, "Excellent analytical mindset across the cohort."),
            ("Teacher", "Prof. Thomas Mathew", "26MCOM_Batch_A", "Commerce", "Financial Accounting", 4.3, 4.2, 4.4, "Consistent engagement in seminar discussions.")
        ]
        cur.executemany("""
            INSERT INTO feedback (
                reviewer_role, reviewer_name, target_name, department,
                subject, metric_1, metric_2, metric_3, comments
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_data)
        conn.commit()
    conn.close()

@st.cache_data(ttl=10)
def load_feedback_df():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM feedback ORDER BY created_at DESC", conn)
    conn.close()
    if not df.empty:
        df["overall_score"] = df[["metric_1", "metric_2", "metric_3"]].mean(axis=1).round(2)
    return df

def insert_feedback(role, reviewer, target, dept, subject, m1, m2, m3, comments):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO feedback (
            reviewer_role, reviewer_name, target_name, department,
            subject, metric_1, metric_2, metric_3, comments
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (role, reviewer, target, dept, subject, m1, m2, m3, comments))
    conn.commit()
    conn.close()
    st.cache_data.clear()

def delete_feedback(record_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM feedback WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    st.cache_data.clear()

init_db()

# ---------------------------------------------------------
# 3. SESSION STATE & SIDEBAR CONTROLS
# ---------------------------------------------------------
if "active_role" not in st.session_state:
    st.session_state.active_role = "Student"

with st.sidebar:
    st.markdown("### 🏛️ CHRIST (Deemed to be University)")
    st.caption("Continuous Internal Feedback & Quality Assurance")
    st.divider()

    selected_role = st.radio(
        "Select Active Portal Mode",
        ["Student", "Teacher"],
        index=0 if st.session_state.active_role == "Student" else 1
    )
    st.session_state.active_role = selected_role

    st.divider()
    st.subheader("🔍 Analytics Filters")
    raw_df = load_feedback_df()

    dept_options = ["All"] + sorted(raw_df["department"].unique().tolist()) if not raw_df.empty else ["All"]
    selected_dept = st.selectbox("Department", dept_options)

    view_perspective = st.selectbox(
        "Metrics Perspective",
        ["All Feedback", "Student → Teacher", "Teacher → Student"]
    )

    min_rating = st.slider("Minimum Overall Rating", 1.0, 5.0, 1.0, 0.5)

# Apply sidebar filters
filtered_df = raw_df.copy()
if not filtered_df.empty:
    if selected_dept != "All":
        filtered_df = filtered_df[filtered_df["department"] == selected_dept]
    if view_perspective == "Student → Teacher":
        filtered_df = filtered_df[filtered_df["reviewer_role"] == "Student"]
    elif view_perspective == "Teacher → Student":
        filtered_df = filtered_df[filtered_df["reviewer_role"] == "Teacher"]
    filtered_df = filtered_df[filtered_df["overall_score"] >= min_rating]

# ---------------------------------------------------------
# 4. HEADER & KPI METRICS ROW
# ---------------------------------------------------------
st.markdown("""
    <div class="main-header">
        <h1>🎓 CHRIST University — Bidirectional Academic Feedback System</h1>
        <p>Empowering Students & Faculty with Transparent Performance Analytics and Continuous Improvement</p>
    </div>
""", unsafe_allow_html=True)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
total_entries = len(filtered_df)
avg_overall = f"{filtered_df['overall_score'].mean():.2f} / 5.0" if total_entries > 0 else "N/A"
student_subs = len(filtered_df[filtered_df["reviewer_role"] == "Student"]) if total_entries > 0 else 0
teacher_subs = len(filtered_df[filtered_df["reviewer_role"] == "Teacher"]) if total_entries > 0 else 0

kpi1.metric("Total Filtered Records", total_entries)
kpi2.metric("Mean Composite Score", avg_overall)
kpi3.metric("Student → Teacher Reviews", student_subs)
kpi4.metric("Teacher → Student Reviews", teacher_subs)

st.divider()

# ---------------------------------------------------------
# 5. SINGLE-PAGE WORKSPACE: SUBMISSION + 2D/3D ANALYTICS
# ---------------------------------------------------------
left_col, right_col = st.columns([1.05, 1.95], gap="large")

# --- LEFT COLUMN: FEEDBACK SUBMISSION FORM ---
with left_col:
    st.subheader(f"📝 Submit {st.session_state.active_role} Feedback")

    if st.session_state.active_role == "Student":
        reviewer_label = "Student Name / Register No."
        target_label = "Faculty Name"
        m1_label = "Clarity & Subject Mastery"
        m2_label = "Engagement & Teaching Pace"
        m3_label = "Mentorship & Availability"
        target_placeholder = "e.g., Dr. Ananya Nair"
    else:
        reviewer_label = "Faculty Name"
        target_label = "Student Name / Class Section"
        m1_label = "Class Participation & Attentiveness"
        m2_label = "CIA & Assignment Punctuality"
        m3_label = "Conceptual & Lab Application"
        target_placeholder = "e.g., 26MCA_Batch_A or Aditya Basu"

    with st.form("feedback_form", clear_on_submit=True):
        reviewer_name = st.text_input(reviewer_label, placeholder="Enter your name or ID")
        target_name = st.text_input(target_label, placeholder=target_placeholder)

        c_dept, c_sub = st.columns(2)
        with c_dept:
            department = st.selectbox(
                "Department",
                ["Computer Science", "Data Science", "Commerce", "Management", "Psychology", "English"]
            )
        with c_sub:
            subject = st.text_input("Course / Subject", placeholder="e.g., Full Stack Web Dev")

        st.markdown("**Evaluation Parameters (1.0 to 5.0)**")
        m1 = st.slider(m1_label, 1.0, 5.0, 4.0, 0.1)
        m2 = st.slider(m2_label, 1.0, 5.0, 4.0, 0.1)
        m3 = st.slider(m3_label, 1.0, 5.0, 4.0, 0.1)

        comments = st.text_area("Qualitative Remarks", placeholder="Constructive observations...", height=90)
        submitted = st.form_submit_button("Submit Feedback to Database", use_container_width=True, type="primary")

        if submitted:
            if not reviewer_name.strip() or not target_name.strip() or not subject.strip():
                st.error("Please fill in Reviewer Name, Target Name, and Course/Subject.")
            else:
                insert_feedback(
                    st.session_state.active_role,
                    reviewer_name.strip(),
                    target_name.strip(),
                    department,
                    subject.strip(),
                    m1, m2, m3,
                    comments.strip()
                )
                st.success("Feedback recorded in SQLite database!")
                st.rerun()

# --- RIGHT COLUMN: 2D & 3D VISUAL ANALYTICS ---
with right_col:
    st.subheader("📊 Visual Performance Analytics (2D & 3D)")

    if filtered_df.empty:
        st.info("No records match the current filter criteria. Adjust filters in the sidebar or add new feedback.")
    else:
        tab_2d, tab_3d, tab_db = st.tabs(["📈 2D Metric Breakdown", "🧊 3D Multi-Axis Space", "🗄️ Database Records & CRUD"])

        # TAB 1: 2D CHARTS
        with tab_2d:
            chart_c1, chart_c2 = st.columns(2)

            with chart_c1:
                st.markdown("**Average Score by Department (2D Bar)**")
                dept_avg = filtered_df.groupby("department")["overall_score"].mean().sort_values()
                fig_bar, ax_bar = plt.subplots(figsize=(5, 3.6))
                bars = ax_bar.barh(dept_avg.index, dept_avg.values, color="#002147", edgecolor="#D4AF37", linewidth=1.2)
                ax_bar.set_xlim(0, 5.5)
                ax_bar.set_xlabel("Mean Composite Score")
                ax_bar.grid(axis="x", linestyle="--", alpha=0.4)
                for bar in bars:
                    w = bar.get_width()
                    ax_bar.text(w + 0.08, bar.get_y() + bar.get_height()/2, f"{w:.2f}", va="center", fontsize=9)
                plt.tight_layout()
                st.pyplot(fig_bar)
                plt.close(fig_bar)

            with chart_c2:
                st.markdown("**Parameter Comparison by Role (2D Grouped Bar)**")
                role_means = filtered_df.groupby("reviewer_role")[["metric_1", "metric_2", "metric_3"]].mean()
                fig_grp, ax_grp = plt.subplots(figsize=(5, 3.6))
                x = np.arange(3)
                width = 0.35

                if "Student" in role_means.index:
                    ax_grp.bar(x - width/2, role_means.loc["Student"], width, label="Student → Teacher", color="#004080")
                if "Teacher" in role_means.index:
                    ax_grp.bar(x + width/2, role_means.loc["Teacher"], width, label="Teacher → Student", color="#D4AF37")

                ax_grp.set_xticks(x)
                ax_grp.set_xticklabels(["Metric 1\n(Clarity/Part.)", "Metric 2\n(Pace/CIA)", "Metric 3\n(Mentor/Lab)"], fontsize=8.5)
                ax_grp.set_ylim(0, 5.5)
                ax_grp.set_ylabel("Average Rating")
                ax_grp.legend(frameon=False, fontsize=8.5)
                ax_grp.grid(axis="y", linestyle="--", alpha=0.4)
                plt.tight_layout()
                st.pyplot(fig_grp)
                plt.close(fig_grp)

        # TAB 2: 3D CHARTS
        with tab_3d:
            view_3d_type = st.radio(
                "Select 3D Visualization Mode",
                ["3D Scatter (All Evaluation Axes)", "3D Bar Chart (Top Evaluated Entities)"],
                horizontal=True
            )

            fig_3d = plt.figure(figsize=(8.5, 4.8))
            ax_3d = fig_3d.add_subplot(111, projection="3d")

            if view_3d_type == "3D Scatter (All Evaluation Axes)":
                for role, color, marker in [("Student", "#004080", "o"), ("Teacher", "#D4AF37", "^")]:
                    sub = filtered_df[filtered_df["reviewer_role"] == role]
                    if not sub.empty:
                        ax_3d.scatter(
                            sub["metric_1"],
                            sub["metric_2"],
                            sub["metric_3"],
                            c=color,
                            marker=marker,
                            s=90,
                            alpha=0.85,
                            edgecolors="black",
                            label=f"{role} Reviews"
                        )
                ax_3d.set_xlabel("Metric 1 (Clarity / Participation)", labelpad=8)
                ax_3d.set_ylabel("Metric 2 (Pace / Punctuality)", labelpad=8)
                ax_3d.set_zlabel("Metric 3 (Mentorship / Lab)", labelpad=8)
                ax_3d.set_xlim(1, 5.2)
                ax_3d.set_ylim(1, 5.2)
                ax_3d.set_zlim(1, 5.2)
                ax_3d.set_title("3D Evaluation Cluster Across All Three Rubric Dimensions")
                ax_3d.legend(loc="upper left")
            else:
                top_targets = (
                    filtered_df.groupby("target_name")[["metric_1", "metric_2", "metric_3"]]
                    .mean()
                    .head(6)
                )
                n_targets = len(top_targets)
                xpos, ypos = np.meshgrid(np.arange(n_targets), np.arange(3), indexing="ij")
                xpos = xpos.ravel()
                ypos = ypos.ravel()
                zpos = np.zeros_like(xpos)

                dx = 0.45 * np.ones_like(zpos)
                dy = 0.45 * np.ones_like(zpos)
                dz = top_targets.values.ravel()

                colors = ["#002147", "#0055A4", "#D4AF37"] * n_targets
                ax_3d.bar3d(xpos, ypos, zpos, dx, dy, dz, color=colors, shade=True, alpha=0.9)

                ax_3d.set_xticks(np.arange(n_targets) + 0.22)
                ax_3d.set_xticklabels(top_targets.index, rotation=20, ha="right", fontsize=8)
                ax_3d.set_yticks([0.22, 1.22, 2.22])
                ax_3d.set_yticklabels(["Metric 1", "Metric 2", "Metric 3"], fontsize=8.5)
                ax_3d.set_zlabel("Mean Score")
                ax_3d.set_zlim(0, 5.2)
                ax_3d.set_title("3D Entity Performance Matrix (Targets × Rubric Metrics)")

            plt.tight_layout()
            st.pyplot(fig_3d)
            plt.close(fig_3d)

        # TAB 3: DATABASE INSPECTOR & DELETE
        with tab_db:
            st.dataframe(
                filtered_df[[
                    "id", "reviewer_role", "reviewer_name", "target_name",
                    "department", "subject", "metric_1", "metric_2", "metric_3",
                    "overall_score", "comments"
                ]],
                use_container_width=True,
                hide_index=True
            )

            del_c1, del_c2 = st.columns([2, 1])
            with del_c1:
                record_to_delete = st.selectbox(
                    "Select Record ID to Remove",
                    options=filtered_df["id"].tolist(),
                    format_func=lambda x: f"ID #{x} — {filtered_df.loc[filtered_df['id'] == x, 'reviewer_name'].values[0]} → {filtered_df.loc[filtered_df['id'] == x, 'target_name'].values[0]}"
                )
            with del_c2:
                st.write("")
                st.write("")
                if st.button("Delete Selected Record", type="secondary", use_container_width=True):
                    delete_feedback(record_to_delete)
                    st.warning(f"Deleted record #{record_to_delete}.")
                    st.rerun()
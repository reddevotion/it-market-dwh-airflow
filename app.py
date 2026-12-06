import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path
import os
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(__file__).resolve().parent / "marts_data"

st.set_page_config(page_title="IT Job Market & Skill Premium Analytics", layout="wide")

@st.cache_data(ttl=60)
def load_marts():
    db_url = os.getenv("DB_URL")
    if db_url:
        try:
            engine = create_engine(db_url)
            roles = pd.read_sql("SELECT * FROM dm.mart_role_overview", engine)
            skills = pd.read_sql("SELECT * FROM dm.mart_skill_premium", engine)
            trends = pd.read_sql("SELECT * FROM dm.mart_yearly_trends", engine)
            return roles, skills, trends, "Live PostgreSQL DWH (`dm.*`)"
        except Exception:
            pass

    roles = pd.read_csv(DATA_DIR / "mart_role_overview.csv")
    skills = pd.read_csv(DATA_DIR / "mart_skill_premium.csv")
    trends = pd.read_csv(DATA_DIR / "mart_yearly_trends.csv")
    return roles, skills, trends, "Exported DWH Snapshot (`marts_data/`)"

roles_df, skills_df, trends_df, data_source = load_marts()

st.title("IT Job Market & Skill Salary Premium Explorer")
st.caption(f"3-Layer PostgreSQL DWH (Raw → DDS → Data Marts) orchestrated via Apache Airflow | Source: **{data_source}**")

# Sidebar Role Filter (prioritize roles with salary data and sort by vacancy volume)
roles_with_pay = skills_df.dropna(subset=["role_baseline_salary"])["job_title"].unique()
available_roles = sorted(roles_with_pay)
default_idx = available_roles.index("Data Engineer") if "Data Engineer" in available_roles else 0
selected_role = st.sidebar.selectbox("Select Target IT Role", available_roles, index=default_idx)

role_skills = skills_df[skills_df["job_title"] == selected_role].copy()
role_trends = trends_df[trends_df["job_title"] == selected_role].copy()
role_levels = roles_df[roles_df["job_title"] == selected_role].copy()

# Top KPI Row
col1, col2, col3, col4 = st.columns(4)
total_vac = int(role_levels["vacancies_count"].sum())
baseline_sal = role_skills["role_baseline_salary"].dropna().iloc[0] if not role_skills["role_baseline_salary"].dropna().empty else None
avg_app = role_levels["avg_applicants"].mean()
remote_latest = role_trends.sort_values("posting_year")["remote_share_pct"].iloc[-1] if not role_trends.empty else 0

col1.metric("Total Role Vacancies", f"{total_vac:,}")
col2.metric("Role Baseline Median Salary", f"${baseline_sal:,.0f}" if baseline_sal else "N/A")
col3.metric("Avg Applicants / Vacancy", f"{avg_app:.1f}")
col4.metric("Latest Remote Share", f"{remote_latest:.1f}%")


# Row 2: Top Skills Demand vs. Salary Premium
left, right = st.columns(2)

with left:
    st.subheader(f"Top 15 Most Requested Skills — {selected_role}")
    top_demand = role_skills.nsmallest(15, "skill_rank_in_role").sort_values("skill_penetration_pct")
    fig_demand = px.bar(
        top_demand,
        x="skill_penetration_pct",
        y="skill_name",
        orientation="h",
        text="skill_penetration_pct",
        labels={"skill_penetration_pct": "Share of Vacancies (%)", "skill_name": "Skill"},
        color="skill_penetration_pct",
        color_continuous_scale="Blues",
    )
    fig_demand.update_traces(texttemplate="%{text:+.1f}%", textposition="outside")
    fig_demand.update_layout(showlegend=False, coloraxis_showscale=False, height=480)
    st.plotly_chart(fig_demand, use_container_width=True)

with right:
    st.subheader(f"Highest Salary Premium Skills (%) — {selected_role}")
    top_premium = role_skills.dropna(subset=["salary_premium_pct"]).nlargest(15, "salary_premium_pct").sort_values("salary_premium_pct")
    fig_prem = px.bar(
        top_premium,
        x="salary_premium_pct",
        y="skill_name",
        orientation="h",
        text="salary_premium_pct",
        hover_data=["skill_median_salary", "skill_vacancies"],
        labels={"salary_premium_pct": "Salary Premium vs. Role Median (%)", "skill_name": "Skill"},
        color="salary_premium_pct",
        color_continuous_scale="Tealgrn",
    )
    fig_prem.update_traces(texttemplate="%{text:+.1f}%", textposition="outside")
    fig_prem.update_layout(showlegend=False, coloraxis_showscale=False, height=480)
    st.plotly_chart(fig_prem, use_container_width=True)

# Row 3: Yearly Demand & Remote Work Trend
st.subheader(f"Yearly Vacancy Volume & Remote Share Trend — {selected_role}")
fig_trend = px.bar(
    role_trends,
    x="posting_year",
    y="vacancies_count",
    text="vacancies_count",
    color="remote_share_pct",
    color_continuous_scale="Viridis",
    labels={"posting_year": "Year", "vacancies_count": "Vacancies", "remote_share_pct": "Remote (%)"},
)
st.plotly_chart(fig_trend, use_container_width=True)

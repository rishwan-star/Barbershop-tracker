import streamlit as st
import pandas as pd
from datetime import date
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# ----------------------------
# Google Sheets Setup
# ----------------------------
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_dict(st.secrets["gcp_service_account"], scope)
client = gspread.authorize(creds)

SHEET_NAME = "Barbershop Haircuts"
sheet = client.open(SHEET_NAME).sheet1

# ----------------------------
# Load & Save Data
# ----------------------------
def load_data():
    data = sheet.get_all_records()
    return pd.DataFrame(data)

def save_data(entry_date, haircuts):
    sheet.append_row([str(entry_date), haircuts])

df = load_data()

# ----------------------------
# App UI
# ----------------------------
st.title("💈 Barbershop Haircut Tracker")

# ---- Input Section ----
st.header("Add Today's Haircuts")
col1, col2 = st.columns(2)
with col1:
    entry_date = st.date_input("Date", date.today())
with col2:
    haircuts = st.number_input("Number of Haircuts", min_value=0, step=1)

if st.button("Save Entry"):
    save_data(entry_date, haircuts)
    st.success("✅ Entry saved! Refresh the page to see it in the log.")

# ---- Daily Log ----
st.header("Daily Log")
st.dataframe(df)

# ---- Summary & Charts ----
st.header("Summary & Trends")
if not df.empty:
    df["Date"] = pd.to_datetime(df["Date"])
    df["Week"] = df["Date"].dt.strftime("%Y-%W")
    df["Month"] = df["Date"].dt.strftime("%Y-%m")

    # Weekly & Monthly summaries
    weekly = df.groupby("Week")["Haircuts"].sum().reset_index()
    monthly = df.groupby("Month")["Haircuts"].sum().reset_index()

    # --- Averages ---
    total_haircuts = df["Haircuts"].sum()
    total_days = df["Date"].nunique()
    avg_per_day = round(total_haircuts / total_days, 2) if total_days > 0 else 0
    st.metric("📊 Average Haircuts per Day", avg_per_day)

    # --- Income Calculator ---
    st.subheader("💵 Income Calculator")
    price_per_cut = st.number_input("Price per Haircut ($)", min_value=0.0, step=1.0, value=20.0)

    total_income = total_haircuts * price_per_cut
    st.metric("💰 Total Income (All Time)", f"${total_income:,.2f}")

    # --- Top Earning Day ---
    df["Income"] = df["Haircuts"] * price_per_cut
    top_day = df.sort_values("Haircuts", ascending=False).iloc[0]
    top_income = df.sort_values("Income", ascending=False).iloc[0]

    col1, col2 = st.columns(2)
    with col1:
        st.metric("🔥 Busiest Day (Most Haircuts)",
                  f"{int(top_day['Haircuts'])} cuts",
                  top_day["Date"].strftime("%Y-%m-%d"))
    with col2:
        st.metric("💸 Highest Earning Day",
                  f"${top_income['Income']:,.2f}",
                  top_income["Date"].strftime("%Y-%m-%d"))

    # --- Goal Tracker ---
    st.subheader("🎯 Goal Tracker")
    goal_type = st.radio("Choose Goal Type", ["Weekly", "Monthly"])
    goal_value = st.number_input(f"Set {goal_type} Goal (Haircuts)", min_value=1, step=1, value=50)

    if goal_type == "Weekly":
        current_period = df["Week"].iloc[-1]
        current_total = weekly.loc[weekly["Week"] == current_period, "Haircuts"].values[0]
    else:
        current_period = df["Month"].iloc[-1]
        current_total = monthly.loc[monthly["Month"] == current_period, "Haircuts"].values[0]

    progress = min(round((current_total / goal_value) * 100, 2), 100.0)
    st.progress(progress / 100)
    st.write(f"📅 {goal_type} Goal Progress: {current_total}/{goal_value} haircuts ({progress}%)")

    # --- Weekly Income ---
    weekly_income = weekly.copy()
    weekly_income["Income"] = weekly_income["Haircuts"] * price_per_cut
    st.subheader("Weekly Totals")
    st.dataframe(weekly_income)
    st.line_chart(weekly_income.set_index("Week")[["Haircuts", "Income"]])

    # --- Monthly Income ---
    monthly_income = monthly.copy()
    monthly_income["Income"] = monthly_income["Haircuts"] * price_per_cut
    st.subheader("Monthly Totals")
    st.dataframe(monthly_income)
    st.bar_chart(monthly_income.set_index("Month")[["Haircuts", "Income"]])

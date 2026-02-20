import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Personal Finance Chatbot", page_icon="💰", layout="wide")
st.title("Personal Finance Chatbot")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "transactions" not in st.session_state:
    st.session_state.transactions = []
if "persona" not in st.session_state:
    st.session_state.persona = "Neutral"

BACKEND_URL = "http://localhost:8000"

def get_chatbot_response(prompt, persona):
    try:
        response = requests.post(f"{BACKEND_URL}/generate", json={"prompt": prompt, "persona": persona})
        if response.status_code == 200:
            return response.json().get("response", "No response received.")
        else:
            return f"Backend error: {response.status_code}"
    except requests.exceptions.RequestException:
        return "Error: Could not connect to backend."

def get_sentiment(text):
    try:
        response = requests.post(f"{BACKEND_URL}/sentiment", json={"prompt": text})
        if response.status_code == 200:
            return response.json().get("label", "UNKNOWN")
        else:
            return "UNKNOWN"
    except:
        return "UNKNOWN"

def get_budget_summary(transactions):
    try:
        response = requests.post(f"{BACKEND_URL}/budget_summary", json={"transactions": transactions})
        if response.status_code == 200:
            return response.json()
        else:
            return {"summary": {}, "total_spent": 0.0}
    except:
        return {"summary": {}, "total_spent": 0.0}

def get_savings_plan(amount, date):
    try:
        response = requests.post(f"{BACKEND_URL}/plan_savings", json={"amount": amount, "target_date": date})
        if response.status_code == 200:
            return response.json()
        else:
            return {}
    except:
        return {}

with st.sidebar:
    st.header("User Settings")
    st.session_state.persona = st.selectbox("Select Persona",
                                            options=["Neutral", "Conservative", "Aggressive", "Young Professional"],
                                            index=0)
    st.markdown("""
        ---
        **Project:** Personal Finance Chatbot  
        Features: Budget Summaries, Spending Patterns, Savings Planning, Sentiment-Aware Suggestions, Persona-Based Advice, Visual & Textual Feedback
    """)

col1, col2 = st.columns([3,1])

with col1:
    st.subheader("Chat with your Financial Advisor")
    user_input = st.text_input("Enter your question or financial advice request:")
    send_button = st.button("Send")
    if send_button and user_input.strip():
        st.session_state.chat_history.append(("You", user_input))
        sentiment = get_sentiment(user_input)
        st.session_state.chat_history.append(("Sentiment", sentiment))
        with st.spinner("Generating response..."):
            bot_reply = get_chatbot_response(user_input, st.session_state.persona)
        st.session_state.chat_history.append(("Bot", bot_reply))

    for speaker, message in st.session_state.chat_history:
        if speaker == "You":
            st.markdown(f"**You:** {message}")
        elif speaker == "Bot":
            st.markdown(f"**Bot:** {message}")
        else:
            st.markdown(f"*Sentiment of your message: {message}*")

with col2:
    st.subheader("Add Financial Transactions")
    with st.form("transaction_form"):
        amount = st.number_input("Amount", min_value=0.0, format="%.2f")
        category = st.text_input("Category (e.g. Food, Rent, Investment)")
        add_transaction = st.form_submit_button("Add Transaction")
        if add_transaction and category.strip():
            st.session_state.transactions.append({"amount": amount, "category": category})
            st.success(f"Added: ${amount:.2f} for {category}")

    if st.session_state.transactions:
        budget = get_budget_summary(st.session_state.transactions)
        st.subheader("Budget Summary")
        summary = budget.get("summary", {})
        total_spent = budget.get("total_spent", 0.0)

        if summary:
            df_summary = pd.DataFrame(list(summary.items()), columns=["Category", "Amount"])
            st.dataframe(df_summary)
            st.write(f"**Total Spent:** ${total_spent:.2f}")
            st.bar_chart(df_summary.set_index("Category"))
        else:
            st.write("No transaction data available.")

    st.markdown("---")

    st.subheader("Savings Goal Planner")
    with st.form("savings_goal_form"):
        goal_amount = st.number_input("Goal Amount ($)", min_value=0.0, format="%.2f")
        target_date = st.date_input("Target Date")
        calc_savings = st.form_submit_button("Calculate Monthly Savings Required")
        if calc_savings:
            plan = get_savings_plan(goal_amount, target_date.isoformat())
            if "monthly_savings_needed" in plan:
                st.success(f"Monthly savings needed to achieve goal: ${plan['monthly_savings_needed']:.2f}")
            elif "message" in plan:
                st.error(plan["message"])
            else:
                st.error("Could not compute savings plan.")

st.markdown("---")
st.markdown("© Powered by IBM Granite Model and custom Financial Analytics")

import os
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
import torch
from dotenv import load_dotenv
import pandas as pd

load_dotenv()

app = FastAPI()

MODEL_NAME = os.getenv("GRANITE_MODEL_PATH")
HF_TOKEN = os.getenv("HF_TOKEN")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_auth_token=HF_TOKEN)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, token=HF_TOKEN)
device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)

sentiment_analyzer = pipeline("sentiment-analysis")

class RequestBody(BaseModel):
    prompt: str
    persona: str = None

class FinancialData(BaseModel):
    transactions: list

class SavingsGoal(BaseModel):
    amount: float
    target_date: str

@app.post("/generate")
async def generate(request: RequestBody):
    prompt_text = request.prompt
    if request.persona:
        prompt_text = f"Persona: {request.persona}.\n{prompt_text}"
    inputs = tokenizer(prompt_text, return_tensors="pt").to(device)
    outputs = model.generate(**inputs, max_new_tokens=128)
    result = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return {"response": result}

@app.post("/sentiment")
async def analyze_sentiment(text: RequestBody):
    result = sentiment_analyzer(text.prompt)
    return {"label": result[0]['label'], "score": result[0]['score']}

@app.post("/budget_summary")
async def budget_summary(data: FinancialData):
    df = pd.DataFrame(data.transactions)
    if df.empty:
        return {"summary": {}, "total_spent": 0.0}
    summary = df.groupby("category")["amount"].sum().to_dict()
    total_spent = df["amount"].sum()
    return {"summary": summary, "total_spent": total_spent}

@app.post("/plan_savings")
async def plan_savings(goal: SavingsGoal):
    from datetime import datetime
    today = datetime.today()
    try:
        target = datetime.strptime(goal.target_date, "%Y-%m-%d")
    except ValueError:
        return {"message": "Invalid target_date format. Use YYYY-MM-DD."}
    months = (target.year - today.year) * 12 + (target.month - today.month)
    if months <= 0:
        return {"message": "Target date must be in the future."}
    monthly_save = goal.amount / months
    return {"monthly_savings_needed": round(monthly_save, 2)}
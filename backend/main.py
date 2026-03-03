from fastapi import FastAPI

# This initializes your app
app = FastAPI()

@app.get("/")
def home():
    return {"message": "Logistics Ticketing API is Running"}

@app.get("/status")
def check_status():
    return {"status": "Healthy", "version": "1.0.0"}
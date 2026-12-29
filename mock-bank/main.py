import random
from fastapi import FastAPI

app = FastAPI()

@app.post("/charge")
def charge(amount: int):
    return {"status": random.choices(["success", "failed"], weights=[90, 10])[0]}

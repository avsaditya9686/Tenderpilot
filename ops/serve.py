from fastapi.staticfiles import StaticFiles
from backend.main import app

app.mount("/ui", StaticFiles(directory="ui", html=True), name="ui")

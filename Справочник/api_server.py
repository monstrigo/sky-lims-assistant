from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

app = FastAPI()

incoming_commands = []
incoming_test_commands = []
responses = []
check_component_commands = []
check_component_responses = []

class VoiceCommand(BaseModel):
    component: str
    instruments: str
    value: str

class TestCommand(BaseModel):
    name: str

class ComponentCheckCommand(BaseModel):
    name: str


@app.post("/api/check_component")
async def check_component(cmd: ComponentCheckCommand):
    check_component_commands.append(cmd)
    import time
    start = time.time()
    while not check_component_responses and time.time() - start < 1:
        time.sleep(0.05)
    if check_component_responses:
        result = check_component_responses.pop(0)
        return {"exists": result}

    return {"exists": False}
@app.post("/api/voice")
async def receive_voice_command(cmd: VoiceCommand):
    incoming_commands.append(cmd)
    import time
    start = time.time()
    while not responses and time.time() - start < 1:
        time.sleep(0.05)
    if responses:
        result = responses.pop(0)
        if result:
            return {"status": "ok", "message": "Записано"}
        else:
            return {"status": "error", "message": "Компонент не найден"}

    return {"status": "error", "message": "Таймаут"}

@app.post("/api/select_test")
async def select_test(cmd: TestCommand):
    incoming_test_commands.append(cmd)
    return {"status": "ok"}

def run_server():
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
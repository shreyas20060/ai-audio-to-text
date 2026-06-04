import os
from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from celery_worker import process_video

app = FastAPI(title="AI Automatic Caption Generator")

# Allow requests from Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")

os.makedirs('uploads', exist_ok=True)
os.makedirs('outputs', exist_ok=True)

@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    # Save file locally
    file_path = os.path.join("uploads", file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    
    # Dispatch Celery background task
    task = process_video.delay(file_path, file.filename)
    
    return JSONResponse(content={"task_id": task.id})

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    task_result = process_video.AsyncResult(task_id)
    
    response = {
        "task_id": task_id,
        "status": task_result.status,
    }
    
    if task_result.status == "SUCCESS":
        response["result"] = task_result.result
    
    return JSONResponse(content=response)

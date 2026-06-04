import os
import uuid
import time
from celery import Celery
from processor import extract_audio, transcribe_audio_with_timestamps, determine_chunks, overlay_subtitles

celery_app = Celery(
    "tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@celery_app.task(bind=True)
def process_video(self, file_path: str, filename: str):
    self.update_state(state='PROCESSING', meta={'progress': 'Extracting Audio...'})
    
    audio_filename = f"{uuid.uuid4().hex}.wav"
    audio_path = os.path.join("uploads", audio_filename)
    
    try:
        # Phase 3
        extract_audio(file_path, audio_path)
        
        self.update_state(state='PROCESSING', meta={'progress': 'Transcribing...'})
        result = transcribe_audio_with_timestamps(audio_path)
        segments = result.get("segments", [])
        
        # Phase 4
        self.update_state(state='PROCESSING', meta={'progress': 'Chunking subtitles...'})
        chunks = determine_chunks(segments)
        
        # Phase 5
        self.update_state(state='PROCESSING', meta={'progress': 'Rendering Composited Video...'})
        output_filename = f"captioned_{filename}"
        output_path = os.path.join("outputs", output_filename)
        
        overlay_subtitles(file_path, chunks, output_path)
        
        return {
            "status": "completed",
            "output_url": f"/outputs/{output_filename}" 
        }
    finally:
        # cleanup temp audio
        if os.path.exists(audio_path):
            os.remove(audio_path)

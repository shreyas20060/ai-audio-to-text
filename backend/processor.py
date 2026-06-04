import ffmpeg 
import whisper 
from moviepy import VideoFileClip, TextClip, CompositeVideoClip 

# Load model globally to avoid loading on every task
try:
    print("Loading Whisper model...")
    model = whisper.load_model("base")
    print("Whisper model loaded.")
except Exception as e:
    print(f"Error loading whisper model: {e}")
    model = None

def extract_audio(video_path: str, audio_path: str):
    """Extracts audio from video using FFmpeg python wrapper."""
    try:
        (
            ffmpeg
            .input(video_path)
            .output(audio_path, acodec='pcm_s16le', ac=1, ar='16k')
            .overwrite_output()
            .run(quiet=True)
        )
    except ffmpeg.Error as e:
        print(f"FFmpeg error: {e}")
        raise e

def transcribe_audio_with_timestamps(audio_path: str):
    """Transcribe audio with word-level timestamps using Whisper."""
    if not model:
        raise RuntimeError("Whisper model not loaded.")
        
    result = model.transcribe(audio_path, word_timestamps=True)
    return result

def determine_chunks(segments):
    """Phase 4 logic: Chunk words."""
    chunks = []
    current_chunk = []
    chunk_start = 0.0
    
    for segment in segments:
        for word_info in segment.get("words", []):
            word = word_info["word"].strip()
            start = word_info["start"]
            end = word_info["end"]
            
            if not current_chunk:
                chunk_start = start
                
            current_chunk.append({"word": word, "end": end})
            
            # Check constraints: 3 words or duration >= 1.5s
            duration = end - chunk_start
            if len(current_chunk) >= 3 or duration >= 1.5:
                chunk_text = " ".join([w["word"] for w in current_chunk])
                chunks.append({
                    "text": chunk_text,
                    "start_time": chunk_start,
                    "end_time": end
                })
                current_chunk = []
                
    # final flush
    if current_chunk:
        chunk_text = " ".join([w["word"] for w in current_chunk])
        end = current_chunk[-1]["end"]
        chunks.append({
            "text": chunk_text,
            "start_time": chunk_start,
            "end_time": end
        })
        
    return chunks

def overlay_subtitles(video_path, chunks, output_path):
    """Phase 5 logic: Overlay subtitles."""
    video = VideoFileClip(video_path)
    clips = [video]
    
    for chunk in chunks:
        # Note: MoviePy TextClip backend usually needs ImageMagick.
        try:
            txt_clip = TextClip(
                text=chunk["text"], 
                font_size=70, 
                color='white', 
                stroke_color='black', 
                stroke_width=2,
                font='Arial-Bold',
                method='caption',
                size=(video.w * 0.8, None)
            )
        except Exception:
            # Fallback font
            txt_clip = TextClip(
                text=chunk["text"], 
                font_size=70, 
                color='white', 
                stroke_color='black', 
                stroke_width=2,
                method='caption',
                size=(video.w * 0.8, None)
            )
            
        # Position slightly above the bottom
        txt_clip = txt_clip.with_position(('center', video.h * 0.8)).with_start(chunk["start_time"]).with_duration(chunk["end_time"] - chunk["start_time"])
        clips.append(txt_clip)
        
    final_video = CompositeVideoClip(clips)
    final_video.write_videofile(output_path, fps=video.fps, codec="libx264", audio_codec="aac", logger=None)
    video.close()
    final_video.close()


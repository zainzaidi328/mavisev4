import os
import sys

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, UploadFile, File, BackgroundTasks, Query, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import shutil
import uuid
from inference.infer import MaviseInferencer
import torchaudio

# Import DB functions
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend"))
from db import create_user, verify_user, save_video_record, get_user_videos, get_user_stats, get_user_video_timeline, get_recent_videos

app = FastAPI(title="MAVISE API", description="Multimodal Audio-Visual Speech Enhancement")

# Store paths to cleanup later
TEMP_DIR = "temp_uploads"
SAVED_VIDEOS_DIR = "saved_videos"
os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(SAVED_VIDEOS_DIR, exist_ok=True)

# Initialize Inferencer globally.
try:
    import glob
    import os
    ckpts = glob.glob("checkpoints/*.pth")
    ckpt_path = max(ckpts, key=os.path.getctime) if ckpts else "checkpoints/mavise_epoch_50.pth"
    print(f"API loading checkpoint: {ckpt_path}")
    inferencer = MaviseInferencer(ckpt_path, device='cpu')
except Exception as e:
    print("Failed to initialize inferencer:", e)
    inferencer = None

# Initialize Whisper for subtitles
try:
    import whisper
    print("API loading Whisper tiny model for subtitles...")
    whisper_model = whisper.load_model("tiny")
except Exception as e:
    print("Failed to load whisper model:", e)
    whisper_model = None


def cleanup_files(file_paths):
    for f in file_paths:
        if os.path.exists(f):
            os.remove(f)

# ── AUTH ENDPOINTS ──
class AuthRequest(BaseModel):
    username: str
    password: str

@app.post("/auth/login")
def login(req: AuthRequest):
    uid = verify_user(req.username, req.password)
    if uid:
        return {"user_id": uid, "username": req.username}
    return JSONResponse(status_code=401, content={"detail": "Invalid username or password"})

@app.post("/auth/signup")
def signup(req: AuthRequest):
    if not req.username or not req.password:
        return JSONResponse(status_code=400, content={"detail": "Username and password required"})
    if create_user(req.username, req.password):
        return {"success": True}
    return JSONResponse(status_code=409, content={"detail": "Username already exists"})

# ── USER DATA ENDPOINTS ──
@app.get("/user/stats")
def user_stats(user_id: int = Query(...)):
    total = get_user_stats(user_id)
    timeline = get_user_video_timeline(user_id)
    recent = get_recent_videos(user_id, limit=5)
    return {"total": total, "timeline": timeline, "recent": recent}

@app.get("/user/videos")
def user_videos(user_id: int = Query(...)):
    videos = get_user_videos(user_id)
    result = []
    for vid_id, og_name, file_path, created_at in videos:
        filename = os.path.basename(file_path)
        vtt_filename = filename.replace(".mp4", ".vtt")
        vtt_path = file_path.replace(".mp4", ".vtt")
        result.append({
            "id": vid_id,
            "original_name": og_name,
            "filename": filename,
            "vtt_filename": vtt_filename,
            "has_vtt": os.path.exists(vtt_path),
            "created_at": created_at,
        })
    return {"videos": result}

@app.post("/user/save-video")
async def save_video(
    video: UploadFile = File(...),
    user_id: int = Form(...),
    original_name: str = Form("Unknown.mp4"),
    subtitles: UploadFile = File(None),
):
    # Get user_id from form data if not in query
    save_name = f"enhanced_{uuid.uuid4().hex[:8]}.mp4"
    save_path = os.path.join(SAVED_VIDEOS_DIR, save_name)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(video.file, f)
    if subtitles:
        vtt_path = save_path.replace(".mp4", ".vtt")
        with open(vtt_path, "wb") as f:
            shutil.copyfileobj(subtitles.file, f)
    save_video_record(user_id, original_name, save_path)
    return {"success": True}

# ── ENHANCE ENDPOINT (unchanged logic) ──
@app.post("/enhance")
def enhance_endpoint(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    audio: UploadFile = File(None)
):
    if inferencer is None:
        return {"error": "Inferencer not initialized (model not found)"}
        
    req_id = str(uuid.uuid4())
    video_path = os.path.join(TEMP_DIR, f"{req_id}_video.mp4")
    out_audio_path = os.path.join(TEMP_DIR, f"{req_id}_enhanced.wav")
    
    with open(video_path, "wb") as f:
        shutil.copyfileobj(video.file, f)
        
    audio_path = None
    files_to_cleanup = [video_path, out_audio_path]
    
    if audio:
        audio_path = os.path.join(TEMP_DIR, f"{req_id}_audio.wav")
        with open(audio_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
        files_to_cleanup.append(audio_path)
        
    try:
        # Run inference
        waveform = inferencer.enhance(video_path, audio_path)
        import soundfile as sf
        sf.write(out_audio_path, waveform.squeeze().cpu().numpy(), 16000)
        
        # Merge clean audio back into the original video using ffmpeg (preserves original video size/quality)
        import subprocess
        out_video_path = os.path.join(TEMP_DIR, f"{req_id}_enhanced.mp4")
        subprocess.run([
            'ffmpeg', '-y', '-i', video_path, '-i', out_audio_path,
            '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
            out_video_path
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        files_to_cleanup.append(out_video_path)
        
        # Generate subtitles using Whisper
        vtt_path = os.path.join(TEMP_DIR, f"{req_id}_subtitles.vtt")
        if whisper_model is not None:
            import whisper.utils
            result = whisper_model.transcribe(out_audio_path, fp16=False)
            vtt_writer = whisper.utils.get_writer("vtt", TEMP_DIR)
            vtt_writer(result, f"{req_id}_subtitles.vtt", {})
            files_to_cleanup.append(vtt_path)
        else:
            with open(vtt_path, "w", encoding="utf-8") as f:
                f.write("WEBVTT\n\n00:00:00.000 --> 00:00:05.000\n[Subtitles unavailable]\n")
            files_to_cleanup.append(vtt_path)
            
        # Create ZIP file containing video and VTT
        import zipfile
        zip_path = os.path.join(TEMP_DIR, f"{req_id}_enhanced_output.zip")
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            zipf.write(out_video_path, arcname="enhanced_video.mp4")
            zipf.write(vtt_path, arcname="subtitles.vtt")
        
        files_to_cleanup.append(zip_path)
        
        # Schedule cleanup
        background_tasks.add_task(cleanup_files, files_to_cleanup)
        
        return FileResponse(zip_path, media_type="application/zip", filename="enhanced_output.zip")
        
    except Exception as e:
        cleanup_files(files_to_cleanup)
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=400, content={"error": str(e)})

# ── SERVE STATIC FILES ──
# Serve saved videos
app.mount("/saved_videos", StaticFiles(directory=SAVED_VIDEOS_DIR), name="saved_videos")

# Serve static frontend files (CSS, JS)
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Serve index.html at root
@app.get("/")
def serve_index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    return FileResponse(index_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

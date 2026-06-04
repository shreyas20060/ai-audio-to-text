'use client';
import { useState } from 'react';
import axios from 'axios';
import VideoPlayer from '@/components/VideoPlayer';

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [status, setStatus] = useState<string>('');
  const [finalVideoUrl, setFinalVideoUrl] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  const onDragOver = (e: React.DragEvent) => { e.preventDefault(); setDragging(true); }
  const onDragLeave = () => setDragging(false);
  const onDrop = (e: React.DragEvent) => {
    e.preventDefault(); setDragging(false);
    if(e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0]);
    }
  }

  const uploadVideo = async () => {
    if (!file) return;
    setStatus('Uploading...');
    const formData = new FormData();
    formData.append('file', file);
    
    try {
      const res = await axios.post('http://localhost:8000/upload', formData);
      if (res.data.task_id) {
        setTaskId(res.data.task_id);
        setStatus('Processing...');
        pollStatus(res.data.task_id);
      }
    } catch (err) {
      console.error(err);
      setStatus('Upload failed.');
    }
  };

  const pollStatus = async (id: string) => {
    const interval = setInterval(async () => {
      try {
        const res = await axios.get(`http://localhost:8000/status/${id}`);
        // Support direct celery task status OR dictionary result
        const taskStatus = res.data.status;
        setStatus(taskStatus || 'Processing...');
        
        if (taskStatus === 'SUCCESS' || taskStatus === 'completed') {
          clearInterval(interval);
          // Get correct output url payload
          let urlPath = res.data.result?.output_url || res.data.output_url;
          if (!urlPath && res.data.result && typeof res.data.result === 'object') {
              urlPath = res.data.result.output_url;
          }
          setFinalVideoUrl(`http://localhost:8000${urlPath}`);
          setStatus('Completed!');
        } else if (taskStatus === 'FAILURE') {
          clearInterval(interval);
          setStatus('Processing failed.');
        }
      } catch (err) {
        console.error(err);
      }
    }, 2000);
  };

  return (
    <main className="min-h-screen bg-slate-900 text-white flex flex-col items-center py-16 px-4 font-sans">
      <h1 className="text-4xl font-extrabold mb-8 bg-gradient-to-r from-purple-400 to-pink-600 bg-clip-text text-transparent">
        AI Auto-Caption Generator
      </h1>

      {!finalVideoUrl ? (
        <div className="w-full max-w-2xl flex flex-col gap-6">
          <div 
            onDragOver={onDragOver} 
            onDragLeave={onDragLeave} 
            onDrop={onDrop}
            className={`w-full p-12 border-4 border-dashed rounded-2xl flex flex-col items-center justify-center transition-all ${dragging ? 'border-pink-500 bg-pink-500/10' : 'border-slate-700 bg-slate-800'}`}
          >
            <p className="text-xl text-slate-300 mb-4 cursor-pointer">{file ? file.name : "Drag and drop your .mp4 video here"}</p>
            {!file && (
              <label className="bg-purple-600 hover:bg-purple-700 transition px-6 py-3 rounded-full font-bold cursor-pointer shadow-lg hover:shadow-purple-500/20">
                Browse Files
                <input type="file" accept="video/mp4" className="hidden" onChange={(e) => setFile(e.target.files?.[0] || null)} />
              </label>
            )}
          </div>

          <button 
            disabled={!file || status === 'Uploading...' || status === 'Processing...'}
            onClick={uploadVideo}
            className="w-full bg-gradient-to-r from-purple-500 to-indigo-600 hover:from-purple-600 hover:to-indigo-700 text-white font-bold py-4 rounded-xl disabled:opacity-50 transition transform hover:scale-[1.02] active:scale-95 shadow-xl disabled:hover:scale-100"
          >
            Generate Captions
          </button>

          {status && (
            <div className="flex items-center justify-center gap-3 mt-4 text-purple-300">
              {(status === 'Uploading...' || status === 'Processing...' || status === 'PENDING') && (
                <div className="w-5 h-5 rounded-full border-2 border-purple-400 border-t-transparent animate-spin" />
              )}
              <span className="text-lg font-medium tracking-wide">{status}</span>
            </div>
          )}
        </div>
      ) : (
        <div className="w-full max-w-4xl">
           <h2 className="text-2xl font-bold mb-4 text-center">Your Video is Ready!</h2>
           <VideoPlayer 
            options={{
              autoplay: true,
              controls: true,
              responsive: true,
              fluid: true,
              sources: [{
                src: finalVideoUrl,
                type: 'video/mp4'
              }]
            }}
           />
           <button 
             onClick={() => { setFinalVideoUrl(null); setFile(null); setStatus(''); }}
             className="mt-8 relative left-1/2 -translate-x-1/2 bg-slate-800 hover:bg-slate-700 px-6 py-3 rounded-xl font-medium transition"
           >
             Generate Another
           </button>
        </div>
      )}
    </main>
  );
}

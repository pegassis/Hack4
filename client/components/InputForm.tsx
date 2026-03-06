"use client";
import dynamic from "next/dynamic";
import { useEffect, useState, useRef, useCallback, memo } from "react";
import { SubmitHandler, useForm } from "react-hook-form";
const ReactPlayer = dynamic(() => import("react-player"), { ssr: false });

type FormProps = {
  image: FileList;
};

type AccidentEvent = {
  frame: number;
  type: string;
  timestamp: number;
};

// Memoized VideoStream component to prevent re-renders from affecting the stream
const VideoStream = memo(({ videoUrl, onStreamReady }: { 
  videoUrl: string; 
  onStreamReady: () => void;
}) => {
  const imgRef = useRef<HTMLImageElement>(null);
  
  return (
    <img
      ref={imgRef}
      src={videoUrl}
      alt="Processed Video Stream"
      className="w-full h-full object-contain"
      onError={(e) => {
        console.error("❌ Image/Stream error:", e);
        // Don't show error for stream errors - they're expected when stream ends
      }}
      onLoad={() => {
        console.log("✅ Frame loaded");
        onStreamReady();
      }}
    />
  );
}, (prevProps, nextProps) => {
  // Only re-render if the video URL actually changes
  return prevProps.videoUrl === nextProps.videoUrl;
});

VideoStream.displayName = 'VideoStream';

const InputForm = () => {
  const [video, setVideo] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [streamConnected, setStreamConnected] = useState(false);
  const [accidentDetected, setAccidentDetected] = useState(false);
  const [accidentCount, setAccidentCount] = useState(0);
  const [lastAccidentTime, setLastAccidentTime] = useState<string | null>(null);
  const notificationIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const previousAccidentCountRef = useRef(0);
  
  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
    reset,
  } = useForm<FormProps>();

  const imageField = watch("image");

  // Poll for accident notifications
  const pollAccidentNotifications = useCallback(async () => {
    if (!streamConnected) return;
    
    try {
      const response = await fetch(
        "http://127.0.0.1:8080/api/v1/public/accident-notifications"
      );
      
      if (response.ok) {
        const data = await response.json();
        if (data.status === "success" && data.accidents) {
          const currentCount = data.count;
          
          // Check for new accidents
          if (currentCount > previousAccidentCountRef.current) {
            setAccidentDetected(true);
            setAccidentCount(currentCount);
            setLastAccidentTime(new Date().toLocaleTimeString());
            
            // Play notification sound
            playNotificationSound();
          }
          previousAccidentCountRef.current = currentCount;
        }
      }
    } catch (err) {
      console.error("❌ Error polling accident notifications:", err);
    }
  }, [streamConnected]);

  // Play notification sound
  const playNotificationSound = () => {
    try {
      const audio = new Audio('/notification.mp3');
      audio.play().catch(() => {
        // Fallback: try using browser notification API
        if (Notification.permission === "granted") {
          new Notification("Accident Detected!", {
            body: "An accident has been detected in the video.",
            icon: "/assets/MapPin.png"
          });
        }
      });
    } catch (e) {
      console.log("Audio play failed, using browser notification instead");
      if (Notification.permission === "granted") {
        new Notification("Accident Detected!", {
          body: "An accident has been detected in the video.",
          icon: "/assets/MapPin.png"
        });
      }
    }
  };

  // Request notification permission
  useEffect(() => {
    if (typeof window !== 'undefined' && 'Notification' in window) {
      if (Notification.permission === 'default') {
        Notification.requestPermission();
      }
    }
  }, []);

  // Start polling when stream connects
  useEffect(() => {
    if (streamConnected) {
      // Reset previous count when starting new video
      previousAccidentCountRef.current = 0;
      setAccidentDetected(false);
      setAccidentCount(0);
      setLastAccidentTime(null);
      
      // Poll every 2 seconds
      notificationIntervalRef.current = setInterval(pollAccidentNotifications, 2000);
    } else {
      // Stop polling when stream disconnects
      if (notificationIntervalRef.current) {
        clearInterval(notificationIntervalRef.current);
        notificationIntervalRef.current = null;
      }
    }

    return () => {
      if (notificationIntervalRef.current) {
        clearInterval(notificationIntervalRef.current);
      }
    };
  }, [streamConnected, pollAccidentNotifications]);

  const handleReset = async () => {
    // Reset accident detection on server
    try {
      await fetch("http://127.0.0.1:8080/api/v1/public/reset-accident-detection", {
        method: "POST"
      });
    } catch (err) {
      console.error("Error resetting accident detection:", err);
    }
    
    setVideo(null);
    setError(null);
    setSelectedFile(null);
    setUploadProgress(0);
    setStreamConnected(false);
    setAccidentDetected(false);
    setAccidentCount(0);
    setLastAccidentTime(null);
    previousAccidentCountRef.current = 0;
    reset();
  };

  const onSubmit: SubmitHandler<FormProps> = async (data) => {
    if (!data.image || data.image.length === 0) {
      setError("Please select a video file first");
      return;
    }

    setLoading(true);
    setError(null);
    setUploadProgress(0);
    setStreamConnected(false);
    setAccidentDetected(false);
    setAccidentCount(0);
    previousAccidentCountRef.current = 0;
    
    const fileName = data.image[0]?.name || "video";
    console.log("📤 Submitting video:", fileName);
    
    try {
      // First, reset accident detection
      await fetch("http://127.0.0.1:8080/api/v1/public/reset-accident-detection", {
        method: "POST"
      });
      
      const formData = new FormData();
      formData.append("image", data.image[0]);

      console.log("📤 Sending to: http://127.0.0.1:8080/api/v1/public/upload-video");
      
      const response = await fetch(
        "http://127.0.0.1:8080/api/v1/public/upload-video",
        {
          method: "POST",
          body: formData,
        }
      );

      console.log("✅ Response status:", response.status);
      
      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server error: ${response.status} - ${errorText}`);
      }

      const results = await response.json();
      console.log("📦 Server response:", results);
      
      if (results.status === "success") {
        setUploadProgress(100);
        console.log("✅ Upload successful, connecting to video stream...");
        const videoUrl = `http://127.0.0.1:8080/api/v1/public/show-video/static/videos/${results.path}`;
        console.log("🎬 Setting video URL to:", videoUrl);
        setVideo(videoUrl);
        setError(null);
      } else {
        throw new Error(results.message || "Upload failed");
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "An error occurred";
      setError(errorMsg);
      console.error("❌ Model test error:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {}, [video]);
  return (
    <>
      <main className="max-w-[900px] min-h-[400px] mx-auto">
        {/* Accident Alert Banner */}
        {accidentDetected && streamConnected && (
          <div className="mb-4 p-4 bg-red-600 text-white rounded-lg animate-pulse shadow-lg">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="text-3xl">🚨</span>
                <div>
                  <h3 className="font-bold text-lg">⚠️ ACCIDENT DETECTED! ⚠️</h3>
                  <p className="text-sm">
                    {accidentCount} accident{accidentCount > 1 ? 's' : ''} detected
                    {lastAccidentTime && ` at ${lastAccidentTime}`}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setAccidentDetected(false)}
                className="bg-white text-red-600 px-4 py-2 rounded font-bold hover:bg-red-100"
              >
                Dismiss
              </button>
            </div>
          </div>
        )}

        {video ? (
          <div className="space-y-4">
            <div className="w-full min-h-[200px] md:min-h-[400px] border-4 rounded-md border-dashed p-2 bg-black flex items-center justify-center overflow-hidden relative">
              {/* Status indicator */}
              <div className="absolute top-4 right-4 z-20 flex items-center gap-2">
                <div className={`w-3 h-3 rounded-full ${streamConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`}></div>
                <span className="text-white text-xs bg-black/50 px-2 py-1 rounded">
                  {streamConnected ? 'Live' : 'Connecting...'}
                </span>
                {accidentDetected && (
                  <span className="bg-red-600 text-white text-xs px-2 py-1 rounded animate-pulse">
                    🚨 Accident!
                  </span>
                )}
              </div>
              
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-black">
                {!streamConnected && (
                  <div className="absolute inset-0 bg-black/80 flex items-center justify-center z-10">
                    <div className="text-center">
                      <p className="text-white mb-4">🔄 Connecting to video stream...</p>
                      <div className="animate-spin inline-block">⏳</div>
                    </div>
                  </div>
                )}
                {/* Use memoized VideoStream component to prevent re-renders from affecting stream */}
                <VideoStream 
                  videoUrl={video} 
                  onStreamReady={() => {
                    console.log("✅ Stream connected successfully");
                    setStreamConnected(true);
                  }}
                />
              </div>
            </div>
            <div className="space-y-3">
              {!streamConnected ? (
                <div className="p-4 bg-blue-50 border border-blue-200 rounded">
                  <p className="text-center text-sm text-blue-800">
                    <span className="animate-pulse">⏳</span> Processing video with accident detection model...
                  </p>
                  <p className="text-center text-xs text-blue-600 mt-2">This may take 1-5 minutes depending on video length and backend processing</p>
                </div>
              ) : (
                <div className="p-4 bg-green-50 border border-green-200 rounded">
                  <p className="text-center text-sm text-green-800">
                    ✅ Video stream connected - Processing frames in real-time
                    {accidentCount > 0 && (
                      <span className="ml-2 text-red-600 font-bold">
                        | 🚨 {accidentCount} Accident{accidentCount > 1 ? 's' : ''} Detected
                      </span>
                    )}
                  </p>
                </div>
              )}
              <button
                onClick={handleReset}
                className="w-full font-bold py-3 px-8 bg-blue-600 rounded-md text-white hover:bg-blue-700 transition"
              >
                Try Another Video
              </button>
              <p className="text-xs text-gray-500 text-center">
                Having issues? Open DevTools (F12 → Console) to see detailed logs
              </p>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label
                htmlFor="image"
                className="uppercase min-h-[200px] md:min-h-[400px] py-10 border-4 rounded-lg border-dashed bg-slate-100 flex items-center justify-center cursor-pointer hover:bg-slate-200 transition"
              >
                <div className="text-center">
                  <p className="text-lg font-semibold">{imageField && imageField.length > 0 ? `Selected: ${imageField[0]?.name}` : "Click to upload"}</p>
                  <p className="text-sm text-gray-500 mt-2">or drag and drop a video file</p>
                </div>
              </label>
              <input
                type="file"
                accept="video/*"
                {...register("image", {
                  required: "Please select a video file",
                })}
                id="image"
                className="hidden"
              />
              {errors.image && (
                <p className="text-red-600 text-sm mt-2">{errors.image.message}</p>
              )}
            </div>
            <button
              type="submit"
              disabled={loading}
              className="font-bold py-4 px-8 bg-gray-900 rounded-md text-white w-full disabled:opacity-50 hover:bg-gray-800 transition mt-4"
            >
              {loading ? "Processing... (This may take a while)" : "Submit this Video"}
            </button>
            {error && (
              <div className="mt-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded">
                <p className="font-semibold">Error:</p>
                <p>{error}</p>
              </div>
            )}
          </form>
        )}
      </main>
    </>
  );
};

export default InputForm;


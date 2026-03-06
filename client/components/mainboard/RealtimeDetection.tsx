"use client";
import { useEffect, useState, useRef, useCallback } from "react";
import { Camera, CameraOff, AlertTriangle, X, Loader2 } from "lucide-react";

type Props = {
  onClose: () => void;
};

export default function RealtimeDetection({ onClose }: Props) {
  const [streamConnected, setStreamConnected] = useState(false);
  const [accidentDetected, setAccidentDetected] = useState(false);
  const [accidentCount, setAccidentCount] = useState(0);
  const [lastAccidentTime, setLastAccidentTime] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  const [showConfirmation, setShowConfirmation] = useState(false);
  const [isSendingEmail, setIsSendingEmail] = useState(false);
  const [emailSent, setEmailSent] = useState(false);
  const [emailStatus, setEmailStatus] = useState<string>("");
  
  const previousAccidentCountRef = useRef(0);
  const notificationIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const videoRef = useRef<HTMLImageElement>(null);

  const sendAccidentEmail = async (latitude: string, longitude: string, mapLink: string, time: string) => {
    const payload = {
      _subject: "🚨 Crash Detected",
      Message: `An Accident Have Been Detected.\n\nTime: ${time}\nLocation: Lat ${latitude}, Long ${longitude}`,
      Latitude: latitude,
      Longitude: longitude,
      Google_Maps_Link: mapLink,
      Time: time
    };

    const targetEmail = "vanghostar.plays@gmail.com";
    
    const response = await fetch(`https://formsubmit.co/ajax/${targetEmail}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
      },
      body: JSON.stringify(payload),
    });

    return response.ok;
  };

  const handleYes = async () => {
    setIsSendingEmail(true);
    setEmailStatus("Sending...");
    
    let latitude = "0";
    let longitude = "0";
    let mapLink = "https://maps.google.com/?q=0,0";
    const currentTime = new Date().toLocaleString();
    
    if (typeof window !== 'undefined' && navigator.geolocation) {
      try {
        const position = await new Promise<GeolocationPosition>((resolve, reject) => {
          navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 5000 });
        });
        latitude = position.coords.latitude.toFixed(6);
        longitude = position.coords.longitude.toFixed(6);
        mapLink = `https://maps.google.com/?q=${latitude},${longitude}`;
      } catch (err) {
        console.error("Error getting location:", err);
      }
    }
    
    try {
      const success = await sendAccidentEmail(latitude, longitude, mapLink, currentTime);
      if (success) {
        setEmailSent(true);
        setEmailStatus("Alert email sent successfully!");
      } else {
        setEmailStatus("Failed to send email");
      }
    } catch (err) {
      console.error("Error sending email:", err);
      setEmailStatus("Error sending email");
    } finally {
      setIsSendingEmail(false);
      setTimeout(() => {
        setShowConfirmation(false);
        setEmailSent(false);
        setEmailStatus("");
      }, 3000);
    }
  };

  const handleNo = () => {
    setShowConfirmation(false);
  };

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
          
          if (currentCount > previousAccidentCountRef.current) {
            setAccidentDetected(true);
            setAccidentCount(currentCount);
            setLastAccidentTime(new Date().toLocaleTimeString());
            playNotificationSound();
            setShowConfirmation(true);
            setEmailSent(false);
          }
          previousAccidentCountRef.current = currentCount;
        }
      }
    } catch (err) {
      console.error("Error polling accident notifications:", err);
    }
  }, [streamConnected]);

  const playNotificationSound = () => {
    try {
      const audio = new Audio('/notification.mp3');
      audio.play().catch(() => {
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

  const resetAccidentDetection = async () => {
    try {
      await fetch("http://127.0.0.1:8080/api/v1/public/reset-accident-detection", {
        method: "POST"
      });
    } catch (err) {
      console.error("Error resetting accident detection:", err);
    }
  };

  useEffect(() => {
    if (streamConnected) {
      previousAccidentCountRef.current = 0;
      setAccidentDetected(false);
      setAccidentCount(0);
      setLastAccidentTime(null);
      
      notificationIntervalRef.current = setInterval(pollAccidentNotifications, 2000);
    } else {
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

  useEffect(() => {
    resetAccidentDetection();
    
    if (typeof window !== 'undefined' && 'Notification' in window) {
      if (Notification.permission === 'default') {
        Notification.requestPermission();
      }
    }

    const timer = setTimeout(() => {
      setStreamConnected(true);
    }, 2000);

    return () => {
      clearTimeout(timer);
      resetAccidentDetection();
    };
  }, []);

  const handleStreamError = () => {
    setError("Failed to connect to camera stream. Please ensure the backend is running.");
    setStreamConnected(false);
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-xl font-bold flex items-center gap-2">
          <Camera className="w-6 h-6" />
          Realtime Accident Detection
        </h3>
        <button
          onClick={onClose}
          className="p-2 hover:bg-gray-100 rounded-full transition"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {accidentDetected && !showConfirmation && (
        <div className="p-4 bg-red-600 text-white rounded-lg animate-pulse shadow-lg">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <AlertTriangle className="w-8 h-8" />
              <div>
                <h4 className="font-bold text-lg">ACCIDENT DETECTED!</h4>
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

      {showConfirmation && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4 shadow-2xl">
            <div className="text-center">
              <AlertTriangle className="w-16 h-16 mx-auto text-red-600 mb-4" />
              <h3 className="text-xl font-bold mb-2">Any accident happened nearby?</h3>
              <p className="text-gray-600 mb-6">An accident was detected. Would you like to send an alert email?</p>
              
              {(emailSent || emailStatus) && (
                <div className={`mb-4 p-3 rounded-lg ${emailSent ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                  {emailStatus}
                </div>
              )}
              
              <div className="flex gap-4 justify-center">
                <button
                  onClick={handleNo}
                  disabled={isSendingEmail}
                  className="px-6 py-2 bg-gray-200 text-gray-800 rounded-lg hover:bg-gray-300 transition font-semibold disabled:opacity-50"
                >
                  No
                </button>
                <button
                  onClick={handleYes}
                  disabled={isSendingEmail}
                  className="px-6 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition font-semibold disabled:opacity-50 flex items-center gap-2"
                >
                  {isSendingEmail ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Sending...
                    </>
                  ) : (
                    "Yes, Send Alert"
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="w-full min-h-[300px] md:min-h-[400px] border-4 rounded-md border-dashed p-2 bg-black flex items-center justify-center overflow-hidden relative">
        <div className="absolute top-4 right-4 z-20 flex items-center gap-2">
          <div className={`w-3 h-3 rounded-full ${streamConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`}></div>
          <span className="text-white text-xs bg-black/50 px-2 py-1 rounded">
            {streamConnected ? 'Live' : 'Connecting...'}
          </span>
          {accidentDetected && !showConfirmation && (
            <span className="bg-red-600 text-white text-xs px-2 py-1 rounded animate-pulse">
              Accident!
            </span>
          )}
        </div>

        {!streamConnected && !error && (
          <div className="absolute inset-0 bg-black/80 flex items-center justify-center z-10">
            <div className="text-center">
              <p className="text-white mb-4">Connecting to camera...</p>
              <div className="animate-spin inline-block text-2xl">...</div>
            </div>
          </div>
        )}

        {error ? (
          <div className="text-center text-red-500">
            <CameraOff className="w-16 h-16 mx-auto mb-4" />
            <p>{error}</p>
          </div>
        ) : (
          <img
            ref={videoRef}
            src="http://127.0.0.1:8080/api/v1/public/webcam"
            alt="Realtime Video Stream"
            className="w-3/5 h-3/5 object-contain"
            onError={handleStreamError}
            onLoad={() => {
              console.log("Realtime stream connected");
              setStreamConnected(true);
            }}
          />
        )}
      </div>

      {!error && (
        <div className={`p-4 rounded ${streamConnected ? 'bg-green-50 border border-green-200' : 'bg-blue-50 border border-blue-200'}`}>
          <p className="text-center text-sm">
            {streamConnected ? (
              <>
                Realtime monitoring active - Processing camera feed
                {accidentCount > 0 && !showConfirmation && (
                  <span className="ml-2 text-red-600 font-bold">
                    | {accidentCount} Accident{accidentCount > 1 ? 's' : ''} Detected
                  </span>
                )}
              </>
            ) : (
              <>
                <span className="animate-pulse">...</span> Connecting to camera...
              </>
            )}
          </p>
        </div>
      )}

      <p className="text-xs text-gray-500 text-center">
        The camera feed is being processed for accident detection in real-time
      </p>
    </div>
  );
}


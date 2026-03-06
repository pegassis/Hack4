"use client";

import Image from "next/image";
import { useState } from "react";
import InputForm from "@/components/InputForm";
import ModelTest from "@/components/mainboard/ModelTest";
import RealtimeDetection from "@/components/mainboard/RealtimeDetection";
import { Camera } from "lucide-react";

export default function Home() {
  const [showRealtime, setShowRealtime] = useState(false);

  return (
    <div className="container mx-auto p-4">
      {/* Navigation to Sentry Page */}
      <div className="mb-4 flex justify-end">
        <a 
          href="https://hack-nine-eta.vercel.app/"
          target="_blank"
          rel="noopener noreferrer"
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors flex items-center gap-2"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          </svg>
          Sentry App
        </a>
      </div>
      
      {showRealtime ? (
        <RealtimeDetection onClose={() => setShowRealtime(false)} />
      ) : (
        <>
          <div className="mb-4 flex justify-center">
            <button 
              onClick={() => setShowRealtime(true)}
              className="px-6 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors flex items-center gap-2 font-semibold"
            >
              <Camera className="w-5 h-5" />
              Realtime
            </button>
          </div>
          <ModelTest />
        </>
      )}
    </div>
  );
}

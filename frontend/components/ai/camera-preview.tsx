"use client";

import React, { useRef, useState, useEffect } from "react";
import { SkeletonOverlay } from "./skeleton-overlay";
import { Camera, CameraOff, AlertCircle, RefreshCw, Eye } from "lucide-react";
import { Button } from "@/components/ui/button";

interface CameraPreviewProps {
  isStreaming: boolean;
  onStreamToggle?: (active: boolean) => void;
  accuracy: number;
}

export function CameraPreview({ isStreaming, onStreamToggle, accuracy }: CameraPreviewProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [isInitializing, setIsInitializing] = useState(false);

  const startCamera = async () => {
    setIsInitializing(true);
    setCameraError(null);

    try {
      if (!navigator?.mediaDevices?.getUserMedia) {
        throw new Error("WebCam MediaDevices API is not supported in this browser.");
      }

      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: "user",
        },
        audio: false,
      });

      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
      onStreamToggle?.(true);
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : "Camera access was denied or device is not available.";
      setCameraError(message);
      onStreamToggle?.(false);
    } finally {
      setIsInitializing(false);
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    onStreamToggle?.(false);
  };

  // Safe disposal of camera hardware tracks on unmount
  useEffect(() => {
    return () => {
      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }
    };
  }, [stream]);

  return (
    <div className="relative w-full aspect-video rounded-2xl overflow-hidden bg-slate-950 border border-border shadow-2xl flex items-center justify-center">
      {/* Video Stream Element */}
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className={`w-full h-full object-cover transform -scale-x-100 transition-opacity duration-300 ${
          stream ? "opacity-100" : "opacity-0"
        }`}
      />

      {/* Skeleton Landmark Layer */}
      <SkeletonOverlay isActive={Boolean(stream)} accuracy={accuracy} />

      {/* Standby / Permission Interface when camera is off */}
      {!stream && (
        <div className="absolute inset-0 flex flex-col items-center justify-center p-6 text-center bg-gradient-to-b from-slate-950/90 to-slate-900/90 z-10 space-y-4">
          <div className="w-16 h-16 rounded-2xl bg-slate-800/80 border border-slate-700 flex items-center justify-center text-primary shadow-inner">
            <Camera className="w-8 h-8" />
          </div>

          <div className="space-y-1 max-w-sm">
            <h3 className="font-semibold text-base text-slate-100">
              Camera Ready for Posture Tracking
            </h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              Enable your camera to activate real-time biomechanical analysis. Camera frames remain
              processed on-device for posture feedback.
            </p>
          </div>

          {cameraError && (
            <div className="p-3 rounded-lg bg-red-950/40 border border-red-500/30 text-red-300 text-xs flex items-center gap-2 max-w-md">
              <AlertCircle className="w-4 h-4 shrink-0 text-red-400" />
              <span>{cameraError}</span>
            </div>
          )}

          <Button
            onClick={startCamera}
            disabled={isInitializing}
            variant="default"
            size="sm"
            className="shadow-lg shadow-primary/25"
          >
            {isInitializing ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 mr-2 animate-spin" />
                <span>Requesting Camera...</span>
              </>
            ) : (
              <>
                <Camera className="w-3.5 h-3.5 mr-2" />
                <span>Enable Camera Feed</span>
              </>
            )}
          </Button>
        </div>
      )}

      {/* Overlay Status Pills when active */}
      {stream && (
        <div className="absolute top-4 left-4 z-30 flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 backdrop-blur-md">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            MediaPipe Tracking Active
          </span>
          <Button
            onClick={stopCamera}
            variant="outline"
            size="sm"
            className="h-7 text-xs bg-slate-900/80 border-slate-700 text-slate-300 hover:text-white backdrop-blur-md"
          >
            <CameraOff className="w-3.5 h-3.5 mr-1" />
            Stop Camera
          </Button>
        </div>
      )}
    </div>
  );
}


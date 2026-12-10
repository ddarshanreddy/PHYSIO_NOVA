"use client";

import React, { useRef, useState, useEffect, useCallback } from "react";
import { SkeletonOverlay } from "./skeleton-overlay";
import { Camera, CameraOff, AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { DetectedDeviation, JointAngleTelemetry, PoseLandmark, PostureStatus } from "@/types";

interface CameraPreviewProps {
  isStreaming: boolean;
  onStreamToggle?: (active: boolean) => void;
  captureActive?: boolean;
  onFrameCapture?: (dataUrl: string) => Promise<void> | void;
  landmarks?: PoseLandmark[];
  postureStatus?: PostureStatus;
  deviations?: DetectedDeviation[];
  jointAngles?: JointAngleTelemetry[];
  correctionMessage?: string | null;
  fps?: number;
}

export function CameraPreview({
  isStreaming,
  onStreamToggle,
  captureActive = false,
  onFrameCapture,
  landmarks = [],
  postureStatus = "UNCERTAIN",
  deviations = [],
  jointAngles = [],
  correctionMessage,
  fps = 5,
}: CameraPreviewProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const inFlightRef = useRef(false);
  const onFrameRef = useRef(onFrameCapture);
  onFrameRef.current = onFrameCapture;

  const [stream, setStream] = useState<MediaStream | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [isInitializing, setIsInitializing] = useState(false);

  const startCamera = async () => {
    setIsInitializing(true);
    setCameraError(null);

    try {
      if (!navigator?.mediaDevices?.getUserMedia) {
        throw new Error("Webcam MediaDevices API is not supported in this browser.");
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

  const stopCamera = useCallback(() => {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    onStreamToggle?.(false);
  }, [stream, onStreamToggle]);

  // Safe disposal of camera hardware tracks on unmount or when parent stops stream
  useEffect(() => {
    if (!isStreaming && stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
    }
  }, [isStreaming, stream]);

  useEffect(() => {
    return () => {
      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }
    };
  }, [stream]);

  // Non-blocking throttled frame capture loop for real-time MediaPipe + ML analysis
  useEffect(() => {
    if (!stream || !isStreaming || !captureActive || !onFrameRef.current) return;

    if (!canvasRef.current) {
      canvasRef.current = document.createElement("canvas");
    }

    const intervalMs = Math.max(120, Math.round(1000 / fps));
    const timer = window.setInterval(async () => {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      if (!video || !canvas || video.readyState < 2 || inFlightRef.current) return;
      if (video.videoWidth === 0 || video.videoHeight === 0) return;

      const targetW = 640;
      const targetH = Math.round((video.videoHeight / video.videoWidth) * targetW) || 360;
      canvas.width = targetW;
      canvas.height = targetH;

      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      ctx.drawImage(video, 0, 0, targetW, targetH);
      const dataUrl = canvas.toDataURL("image/jpeg", 0.72);

      inFlightRef.current = true;
      try {
        await onFrameRef.current?.(dataUrl);
      } finally {
        inFlightRef.current = false;
      }
    }, intervalMs);

    return () => {
      window.clearInterval(timer);
      inFlightRef.current = false;
    };
  }, [stream, isStreaming, captureActive, fps]);

  const borderClass = !stream
    ? "border-border"
    : postureStatus === "CORRECT"
    ? "border-emerald-500/70 shadow-emerald-500/15"
    : postureStatus === "INCORRECT"
    ? "border-red-500/80 shadow-red-500/20"
    : "border-primary/50";

  return (
    <div
      className={`relative w-full aspect-video rounded-2xl overflow-hidden bg-slate-950 border-2 shadow-2xl flex items-center justify-center transition-colors duration-200 ${borderClass}`}
    >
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

      {/* Real-time MediaPipe Skeleton Landmark Layer */}
      <SkeletonOverlay
        isActive={Boolean(stream)}
        landmarks={landmarks}
        postureStatus={postureStatus}
        deviations={deviations}
        jointAngles={jointAngles}
        correctionMessage={correctionMessage}
      />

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
              Enable your camera to activate live MediaPipe pose detection, green/red posture
              feedback, and automatic repetition counting.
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
            {captureActive ? "Live AI Tracking" : "Camera Ready"}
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

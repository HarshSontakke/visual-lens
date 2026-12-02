import { useEffect, useRef, useState } from "react";

type Props = { onPhoto: (f: File) => void; onClose: () => void };

export default function CameraCapture({ onPhoto, onClose }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const [step, setStep] = useState<"explain" | "live" | "denied">("explain");

  useEffect(() => {
    navigator.permissions?.query({ name: "camera" as PermissionName })
      .then((s) => { if (s.state === "denied") setStep("denied"); })
      .catch(() => {});
    return () => stream.current?.getTracks().forEach((t) => t.stop());
  }, []);

  useEffect(() => {
    if (step === "live" && video.current) video.current.srcObject = stream.current;
  }, [step]);

  async function start() {
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      setStep("live");
    } catch {
      setStep("denied");
    }
  }

  function snap() {
    const v = video.current!;
    const c = document.createElement("canvas");
    c.width = v.videoWidth;
    c.height = v.videoHeight;
    c.getContext("2d")!.drawImage(v, 0, 0);
    c.toBlob((b) => {
      stream.current?.getTracks().forEach((t) => t.stop());
      if (b) onPhoto(new File([b], "camera.jpg", { type: "image/jpeg" }));
    }, "image/jpeg", 0.9);
  }

  return (
    <div className="camera">
      {step === "explain" && (<>
        <p>Visual-Lens needs your camera to scan a product. The photo is used only for this search.</p>
        <button className="btn primary" onClick={start}>Continue</button>
      </>)}
      {step === "live" && (<>
        <video ref={video} autoPlay playsInline muted />
        <button className="btn primary" onClick={snap}>Capture</button>
      </>)}
      {step === "denied" && (
        <p>Camera access is blocked. Turn it on in your browser's site settings, or use "Choose from gallery".</p>
      )}
      <button className="btn" onClick={onClose}>Close</button>
    </div>
  );
}

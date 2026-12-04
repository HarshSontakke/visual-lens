import { useEffect, useRef, useState } from "react";

type Props = { onPhoto: (f: File) => void; onClose: () => void };

export default function CameraCapture({ onPhoto, onClose }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const [step, setStep] = useState<"explain" | "live" | "denied">("explain");
  const [flash, setFlash] = useState(false);
  const close = useRef(onClose);
  useEffect(() => { close.current = onClose; });

  useEffect(() => {
    navigator.permissions?.query({ name: "camera" as PermissionName })
      .then((s) => { if (s.state === "denied") setStep("denied"); })
      .catch(() => {});
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close.current(); };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      stream.current?.getTracks().forEach((t) => t.stop());
    };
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
    setFlash(true);
    c.toBlob((b) => {
      stream.current?.getTracks().forEach((t) => t.stop());
      // let the flash play before the modal closes
      if (b) setTimeout(() => onPhoto(new File([b], "camera.jpg", { type: "image/jpeg" })), 220);
    }, "image/jpeg", 0.9);
  }

  return (
    <div className="modal" onClick={onClose}>
      <div className="sheet" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Camera">
        <button className="close" onClick={onClose} aria-label="Close">×</button>
        {step === "explain" && (
          <div className="cam-text">
            <div className="lens small" aria-hidden><span /><span /><span /></div>
            <h2>Scan a product</h2>
            <p>Visual-Lens needs your camera to scan a product. The photo is used only for this search.</p>
            <button className="btn primary big" onClick={start}>Turn on camera</button>
          </div>
        )}
        {step === "live" && (
          <>
            <div className="viewfinder">
              <video ref={video} autoPlay playsInline muted />
              <i className="corner tl" /><i className="corner tr" /><i className="corner bl" /><i className="corner br" />
              {flash && <div className="flash" />}
            </div>
            <button className="shutter" onClick={snap} disabled={flash} aria-label="Capture"><span /></button>
          </>
        )}
        {step === "denied" && (
          <div className="cam-text">
            <h2>Camera blocked</h2>
            <p>Turn on camera access in your browser's site settings, or use "Gallery" instead.</p>
            <button className="btn" onClick={onClose}>OK</button>
          </div>
        )}
      </div>
    </div>
  );
}

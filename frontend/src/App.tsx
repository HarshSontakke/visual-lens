import { useState, type ChangeEvent } from "react";
import CameraCapture from "./CameraCapture";
import "./App.css";

type Box = { label: string; score: number; box: [number, number, number, number] };
type Product = { id: number; name: string; brand?: string; price?: number; score: number; image_url: string };

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [size, setSize] = useState({ w: 1, h: 1 });
  const [boxes, setBoxes] = useState<Box[]>([]);
  const [picked, setPicked] = useState<Box | null>(null);
  const [text, setText] = useState("");
  const [priceMax, setPriceMax] = useState("");
  const [results, setResults] = useState<Product[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [camera, setCamera] = useState(false);
  const [brand, setBrand] = useState("");

  async function choose(f: File) {
    setFile(f); setPreview(URL.createObjectURL(f)); setResults([]); setBoxes([]); setPicked(null); setMessage(""); setBrand("");
    const fd = new FormData();
    fd.append("file", f);
    setBusy(true);
    const r = await fetch("/api/detect", { method: "POST", body: fd });
    const data = await r.json();
    setBusy(false);
    if (!r.ok) { setMessage(data.detail); return; }
    setSize({ w: data.width, h: data.height });
    setBoxes(data.boxes);
    setPicked(data.boxes[0] ?? null);
    if (data.warning) setMessage(data.warning);
  }

  async function search() {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("text", text);
    if (picked) fd.append("box", picked.box.join(","));
    if (priceMax) fd.append("price_max", priceMax);
    setBusy(true);
    const r = await fetch("/api/search", { method: "POST", body: fd });
    const data = await r.json();
    setBusy(false);
    if (!r.ok) { setMessage(data.detail); return; }
    setResults(data.results);
    setBrand(data.brand?.label ?? "");
    setMessage(data.warning ?? "");
  }

  async function report(issue: string) {
    const fd = new FormData();
    fd.append("issue", issue);
    fd.append("result_ids", results.map((r) => r.id).join(","));
    await fetch("/api/feedback", { method: "POST", body: fd });
    setMessage("Thanks, noted.");
  }

  const pct = (v: number, of: number) => `${(v / of) * 100}%`;
  const onFile = (e: ChangeEvent<HTMLInputElement>) => { const f = e.target.files?.[0]; if (f) choose(f); };

  return (
    <main>
      <h1>Visual-Lens</h1>
      <div className="row">
        <label className="btn">Choose from gallery<input hidden type="file" accept="image/*" onChange={onFile} /></label>
        <label className="btn">Take photo<input hidden type="file" accept="image/*" capture="environment" onChange={onFile} /></label>
        <button className="btn" onClick={() => setCamera(true)}>Live camera</button>
      </div>
      {camera && <CameraCapture onPhoto={(f) => { setCamera(false); choose(f); }} onClose={() => setCamera(false)} />}
      {preview && (
        <div className="preview">
          <img src={preview} alt="Your photo" />
          {boxes.map((b, i) => {
            const [x0, y0, x1, y1] = b.box;
            return <button key={i} title={b.label} className={b === picked ? "box picked" : "box"} onClick={() => setPicked(b)}
              style={{ left: pct(x0, size.w), top: pct(y0, size.h), width: pct(x1 - x0, size.w), height: pct(y1 - y0, size.h) }} />;
          })}
        </div>
      )}
      <div className="row">
        <input className="grow" placeholder='Optional: "but in blue", "under 2000"' value={text} onChange={(e) => setText(e.target.value)} />
        <input type="number" placeholder="Max price" value={priceMax} onChange={(e) => setPriceMax(e.target.value)} />
        <button className="btn primary" disabled={!file || busy} onClick={search}>{busy ? "Working…" : "Find similar"}</button>
      </div>
      {message && <p className="message">{message}</p>}
      {brand && <p><strong>{brand}</strong></p>}
      <section className="grid">
        {results.map((p) => (
          <article key={p.id}>
            <img src={p.image_url} alt={p.name} loading="lazy" />
            <h3>{p.name}</h3>
            <p>{p.brand ?? "Unknown brand"} · {p.price != null ? `₹${p.price}` : "No price"}</p>
          </article>
        ))}
      </section>
      {results.length > 0 && (
        <div className="row">
          <span>Not right?</span>
          {["Wrong product type", "Wrong brand", "Not similar"].map((i) => (
            <button key={i} className="btn" onClick={() => report(i)}>{i}</button>
          ))}
        </div>
      )}
    </main>
  );
}
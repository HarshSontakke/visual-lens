import { useState, type ChangeEvent, type CSSProperties, type DragEvent } from "react";
import CameraCapture from "./CameraCapture";
import "./App.css";

type Box = { label: string; score: number; box: [number, number, number, number] };
type Product = { id: number; name: string; brand?: string; price?: number; type?: string; score: number; image_url: string };
type Brand = { brand: string | null; confidence: number; label: string };
type Note = { kind: "error" | "info" | "success"; text: string } | null;

const SUGGESTIONS = ["in blue", "in black", "under 2000", "cheaper", "for women", "for men"];
const ISSUES = ["Wrong product type", "Wrong brand", "Not similar"];
const OFFLINE = "Can't reach the server. Is the API running on port 8000?";

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [size, setSize] = useState({ w: 1, h: 1 });
  const [boxes, setBoxes] = useState<Box[]>([]);
  const [picked, setPicked] = useState<Box | null>(null);
  const [text, setText] = useState("");
  const [priceMax, setPriceMax] = useState("");
  const [results, setResults] = useState<Product[]>([]);
  const [note, setNote] = useState<Note>(null);
  const [busy, setBusy] = useState<"" | "detect" | "search">("");
  const [camera, setCamera] = useState(false);
  const [brand, setBrand] = useState<Brand | null>(null);
  const [understood, setUnderstood] = useState<{ style: string; filter: string | null } | null>(null);
  const [run, setRun] = useState(0);
  const [reported, setReported] = useState("");
  const [dragging, setDragging] = useState(false);

  async function post(url: string, fd: FormData) {
    try {
      const r = await fetch(url, { method: "POST", body: fd });
      const data = r.status === 204 ? {} : await r.json();
      if (!r.ok) setNote({ kind: "error", text: data.detail ?? "Something went wrong." });
      return r.ok ? data : null;
    } catch {
      setNote({ kind: "error", text: OFFLINE });
      return null;
    }
  }

  async function choose(f: File) {
    if (preview) URL.revokeObjectURL(preview);
    setFile(f); setPreview(URL.createObjectURL(f));
    setResults([]); setBoxes([]); setPicked(null); setNote(null); setBrand(null); setUnderstood(null); setReported("");
    const fd = new FormData();
    fd.append("file", f);
    setBusy("detect");
    const data = await post("/api/detect", fd);
    setBusy("");
    if (!data) return;
    setSize({ w: data.width, h: data.height });
    setBoxes(data.boxes);
    setPicked(data.boxes[0] ?? null);
    if (data.warning) setNote({ kind: "info", text: data.warning });
  }

  async function search() {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("text", text);
    if (picked) fd.append("box", picked.box.join(","));
    if (priceMax) fd.append("price_max", priceMax);
    setBusy("search"); setNote(null); setReported("");
    const data = await post("/api/search", fd);
    setBusy("");
    if (!data) return;
    setResults(data.results);
    setBrand(data.brand ?? null);
    setUnderstood(data.understood ?? null);
    setRun((n) => n + 1);
    if (data.warning) setNote({ kind: "info", text: data.warning });
  }

  async function report(issue: string) {
    const fd = new FormData();
    fd.append("issue", issue);
    fd.append("result_ids", results.map((r) => r.id).join(","));
    if (await post("/api/feedback", fd)) setReported(issue);
  }

  function addSuggestion(s: string) {
    setText((t) => (t.toLowerCase().includes(s) ? t : [t.trim(), s].filter(Boolean).join(", ")));
  }

  function reset() {
    if (preview) URL.revokeObjectURL(preview);
    setFile(null); setPreview(""); setBoxes([]); setPicked(null); setResults([]);
    setNote(null); setBrand(null); setUnderstood(null); setText(""); setPriceMax(""); setReported("");
  }

  const pct = (v: number, of: number) => `${(v / of) * 100}%`;
  const onFile = (e: ChangeEvent<HTMLInputElement>) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) choose(f); };
  const onDrop = (e: DragEvent) => {
    e.preventDefault(); setDragging(false);
    const f = e.dataTransfer.files?.[0];
    if (f?.type.startsWith("image/")) choose(f);
  };
  const delay = (i: number) => ({ "--i": i } as CSSProperties);

  const pickers = (
    <div className="actions">
      <label className="btn">
        <Icon d="M4 16l4-4 4 4 4-6 4 6M4 4h16v16H4z" /> Gallery
        <input hidden type="file" accept="image/*" onChange={onFile} />
      </label>
      <label className="btn">
        <Icon d="M3 8h4l2-3h6l2 3h4v12H3zM12 17a4 4 0 100-8 4 4 0 000 8z" /> Take photo
        <input hidden type="file" accept="image/*" capture="environment" onChange={onFile} />
      </label>
      <button className="btn" onClick={() => setCamera(true)}>
        <Icon d="M15 10l5-3v10l-5-3M3 6h12v12H3z" /> Live camera
      </button>
    </div>
  );

  return (
    <div className="page">
      <div className="glow" aria-hidden />
      <header className="top">
        <button className="logo" onClick={reset} title="Start over">
          <span className="mark"><span /></span>
          Visual-Lens
        </button>
        <span className="tag">44k products · CLIP + Qdrant</span>
      </header>

      <main>
        {!preview && (
          <section
            className={`drop ${dragging ? "over" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <div className="lens" aria-hidden><span /><span /><span /></div>
            <h1>Snap it. <em>Find it.</em></h1>
            <p className="sub">Drop a product photo here, or pick one below. Then refine it in plain words, like <q>but in blue, under 2000</q>.</p>
            {pickers}
          </section>
        )}

        {preview && (
          <section className="workspace">
            <div className="card photo">
              <div className={`preview ${busy ? "scanning" : ""}`}>
                <img src={preview} alt="Your photo" />
                {boxes.map((b, i) => {
                  const [x0, y0, x1, y1] = b.box;
                  return (
                    <button key={i} title={b.label} style={{ ...delay(i), left: pct(x0, size.w), top: pct(y0, size.h), width: pct(x1 - x0, size.w), height: pct(y1 - y0, size.h) }}
                      className={b === picked ? "box picked" : "box"} onClick={() => setPicked(b)}>
                      <span>{b.label}</span>
                    </button>
                  );
                })}
                {busy && <div className="scanline" aria-hidden />}
              </div>
              <p className="hint">
                {busy === "detect" ? "Looking for products…" : boxes.length > 1 ? `${boxes.length} items found. Tap one to search for it.` : boxes.length ? `Found: ${boxes[0].label}` : "Searching the whole photo."}
              </p>
              {pickers}
            </div>

            <div className="card refine">
              <h2>Refine</h2>
              <input className="field" placeholder='Optional: "but in blue", "under 2000"' value={text}
                onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && search()} />
              <div className="chips">
                {SUGGESTIONS.map((s) => (
                  <button key={s} className={`chip ${text.toLowerCase().includes(s) ? "on" : ""}`} onClick={() => addSuggestion(s)}>+ {s}</button>
                ))}
              </div>
              <label className="price">
                <span>Max price ₹</span>
                <input className="field" type="number" min={0} placeholder="Any" value={priceMax} onChange={(e) => setPriceMax(e.target.value)} />
              </label>
              <button className="btn primary big" disabled={!file || !!busy} onClick={search}>
                {busy === "search" ? <><span className="spinner" /> Searching…</> : <><Icon d="M11 18a7 7 0 100-14 7 7 0 000 14zM21 21l-5-5" /> Find similar</>}
              </button>

              {brand?.brand && (
                <div className="brand" key={`b${run}`}>
                  <span className="label">Brand</span>
                  <strong>{brand.brand}</strong>
                  <div className="meter"><i style={{ width: `${Math.round(brand.confidence * 100)}%` }} /></div>
                  <small>{Math.round(brand.confidence * 100)}% confident</small>
                </div>
              )}
              {understood && (understood.style || understood.filter) && (
                <div className="understood" key={`u${run}`}>
                  <span className="label">Understood</span>
                  {understood.style && <span className="pill">style: {understood.style}</span>}
                  {understood.filter && <span className="pill">filters applied</span>}
                </div>
              )}
            </div>
          </section>
        )}

        {note && <div className={`note ${note.kind}`} key={note.text} role="status">{note.text}</div>}

        {busy === "search" && (
          <section className="grid">
            {Array.from({ length: 8 }, (_, i) => <div key={i} className="skeleton" style={delay(i)} />)}
          </section>
        )}

        {!busy && results.length > 0 && (
          <>
            <div className="results-head">
              <h2>{results.length} similar products</h2>
            </div>
            <section className="grid" key={run}>
              {results.map((p, i) => (
                <article key={p.id} className="product" style={delay(i)}>
                  <div className="thumb">
                    <img src={p.image_url} alt={p.name} loading="lazy" />
                    <span className="match">{Math.round(p.score * 100)}%</span>
                  </div>
                  <div className="info">
                    {p.type && <span className="type">{p.type}</span>}
                    <h3>{p.name}</h3>
                    <div className="meta">
                      <span>{p.brand ?? "Unknown brand"}</span>
                      <strong>{p.price != null ? `₹${p.price.toLocaleString("en-IN")}` : "—"}</strong>
                    </div>
                  </div>
                </article>
              ))}
            </section>
            <div className="feedback">
              {reported ? (
                <span className="thanks">✓ Thanks, we noted “{reported}”.</span>
              ) : (<>
                <span>Not right?</span>
                {ISSUES.map((i) => <button key={i} className="chip" onClick={() => report(i)}>{i}</button>)}
              </>)}
            </div>
          </>
        )}
      </main>

      {camera && <CameraCapture onPhoto={(f) => { setCamera(false); choose(f); }} onClose={() => setCamera(false)} />}
    </div>
  );
}

function Icon({ d }: { d: string }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d={d} />
    </svg>
  );
}

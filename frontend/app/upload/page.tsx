"use client";

import { useState } from "react";
import { api } from "../../lib/api";

const SOURCES = [
  { value: "amazon", label: "Amazon order history (CSV)" },
  { value: "blinkit", label: "Blinkit export (CSV)" },
  { value: "bigbasket", label: "BigBasket export (CSV)" },
  { value: "reliance", label: "Reliance Retail bill (PDF)" },
];

export default function UploadPage() {
  const [source, setSource] = useState("amazon");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [parseRes, setParseRes] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  const upload = async () => {
    if (!file) return;
    setBusy(true); setErr(null); setResult(null); setParseRes(null);
    try {
      const r = await api.upload(file, source);
      setResult(r);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const runParse = async () => {
    setBusy(true); setErr(null);
    try { setParseRes(await api.parse()); }
    catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Upload order history</h1>
        <p className="text-slate-600">Drop in a CSV from Amazon / Blinkit / BigBasket, or a Reliance PDF bill.</p>
      </div>

      <div className="bg-white p-6 rounded-lg border space-y-4">
        <label className="block">
          <span className="text-sm font-medium">Source</span>
          <select
            value={source}
            onChange={(e) => setSource(e.target.value)}
            className="mt-1 block w-full px-3 py-2 rounded-md border border-slate-300"
          >
            {SOURCES.map((s) => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="text-sm font-medium">File</span>
          <input
            type="file"
            accept=".csv,.pdf"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="mt-1 block w-full text-sm"
          />
        </label>

        <button
          onClick={upload}
          disabled={!file || busy}
          className="px-4 py-2 rounded-md bg-brand-600 text-white font-medium hover:bg-brand-700 disabled:opacity-50"
        >
          {busy ? "Uploading…" : "Upload"}
        </button>

        {result && (
          <div className="bg-emerald-50 text-emerald-800 text-sm p-3 rounded">
            ✅ Ingested <b>{result.rows_ingested}</b> rows from <b>{result.source}</b>.
          </div>
        )}
        {err && <div className="bg-red-50 text-red-800 text-sm p-3 rounded">{err}</div>}
      </div>

      <div className="bg-white p-6 rounded-lg border space-y-3">
        <h2 className="font-semibold">Step 2 — Normalize products</h2>
        <p className="text-sm text-slate-600">
          Cluster aliases like "Aashirvaad Atta 5kg" and "AASHIRVAAD WHOLE WHEAT 5KG" into one canonical product.
        </p>
        <button
          onClick={runParse}
          disabled={busy}
          className="px-4 py-2 rounded-md bg-slate-800 text-white text-sm hover:bg-slate-900 disabled:opacity-50"
        >
          Run normalizer
        </button>
        {parseRes && (
          <div className="bg-emerald-50 text-emerald-800 text-sm p-3 rounded">
            ✅ {parseRes.products_normalized} products, {parseRes.aliases_added} aliases linked.
          </div>
        )}
      </div>
    </div>
  );
}

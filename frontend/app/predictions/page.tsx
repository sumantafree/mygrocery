"use client";

import { useState } from "react";
import { api } from "../../lib/api";

export default function PredictionsPage() {
  const [rows, setRows] = useState<any[]>([]);
  const [month, setMonth] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const generate = async () => {
    setBusy(true); setErr(null);
    try { setRows(await api.predict(month || undefined)); }
    catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="text-2xl font-bold">Monthly predictions</h1>
          <p className="text-slate-600">What you're likely to need next month, with confidence scores.</p>
        </div>

        <div className="ml-auto flex gap-2 items-end">
          <label className="text-sm">
            <span className="block text-slate-600">Target month</span>
            <input
              type="date"
              value={month}
              onChange={(e) => setMonth(e.target.value)}
              className="mt-1 px-3 py-2 rounded border border-slate-300"
            />
          </label>
          <button
            onClick={generate}
            disabled={busy}
            className="px-4 py-2 rounded-md bg-brand-600 text-white font-medium hover:bg-brand-700 disabled:opacity-50"
          >
            {busy ? "Predicting…" : "Generate"}
          </button>
        </div>
      </div>

      {err && <div className="bg-red-50 text-red-800 p-3 rounded text-sm">{err}</div>}

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {rows.map((r, i) => (
          <div key={i} className="bg-white border rounded-lg p-4 shadow-sm">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold">{r.canonical_name}</h3>
              <ConfidenceBadge value={r.confidence} />
            </div>
            <p className="mt-2 text-2xl font-bold">
              {r.predicted_quantity}
              <span className="text-base font-normal text-slate-500"> {r.base_unit ?? ""}</span>
            </p>
            <p className="mt-1 text-xs text-slate-500">{r.reasoning}</p>
          </div>
        ))}
        {!rows.length && !busy && (
          <p className="col-span-full text-center text-slate-500 py-12">
            No predictions yet — click <b>Generate</b>.
          </p>
        )}
      </div>
    </div>
  );
}

function ConfidenceBadge({ value }: { value: number }) {
  const pct = Math.round((value || 0) * 100);
  const color =
    pct >= 70 ? "bg-emerald-100 text-emerald-700"
    : pct >= 40 ? "bg-amber-100 text-amber-700"
    : "bg-slate-100 text-slate-600";
  return <span className={`text-xs px-2 py-0.5 rounded ${color}`}>{pct}%</span>;
}

"use client";

import { useState } from "react";
import { api } from "../../lib/api";

const PLATFORM_LABEL: Record<string, string> = {
  amazon_fresh: "Amazon Fresh",
  blinkit: "Blinkit",
  bigbasket: "BigBasket",
};

export default function DealsPage() {
  const [deals, setDeals] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [sendStatus, setSendStatus] = useState<string | null>(null);
  const [phone, setPhone] = useState("");

  const findDeals = async () => {
    setBusy(true); setErr(null); setSendStatus(null);
    try { setDeals(await api.findDeals()); }
    catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  const sendWA = async () => {
    setBusy(true); setSendStatus(null); setErr(null);
    try {
      const r = await api.sendWhatsapp(phone || undefined, true);
      setSendStatus(r.sent ? `✅ Sent (sid ${r.message_sid})` : `Logged dry-run preview: ${r.body_preview}`);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const grouped = deals.reduce<Record<string, any[]>>((acc, d) => {
    (acc[d.canonical_name] ||= []).push(d);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="text-2xl font-bold">Best deals</h1>
          <p className="text-slate-600">Live prices across Amazon Fresh, Blinkit, BigBasket.</p>
        </div>
        <div className="ml-auto flex gap-2">
          <button
            onClick={findDeals}
            disabled={busy}
            className="px-4 py-2 rounded-md bg-brand-600 text-white font-medium hover:bg-brand-700 disabled:opacity-50"
          >
            {busy ? "Scraping…" : "🔍 Find deals"}
          </button>
        </div>
      </div>

      {err && <div className="bg-red-50 text-red-800 p-3 rounded text-sm">{err}</div>}

      <div className="space-y-6">
        {Object.entries(grouped).map(([name, items]) => (
          <div key={name} className="bg-white border rounded-lg overflow-hidden">
            <div className="px-4 py-3 bg-slate-50 border-b font-semibold">{name}</div>
            <div className="grid md:grid-cols-3">
              {items.map((d) => (
                <div
                  key={d.id}
                  className={`p-4 border-b md:border-b-0 md:border-r last:border-0 ${
                    d.is_best_price ? "bg-emerald-50" : ""
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-medium text-slate-600">
                      {PLATFORM_LABEL[d.platform] || d.platform}
                    </span>
                    {d.is_best_price && (
                      <span className="text-xs px-2 py-0.5 rounded bg-emerald-600 text-white">BEST</span>
                    )}
                  </div>
                  <p className="text-sm font-medium line-clamp-2">{d.matched_title}</p>
                  <div className="mt-2 text-lg font-bold">
                    {d.price ? `₹${Number(d.price).toFixed(0)}` : "—"}
                    {d.pack_size_value && (
                      <span className="ml-1 text-xs text-slate-500">
                        ({d.pack_size_value}{d.pack_size_unit})
                      </span>
                    )}
                  </div>
                  {d.unit_price && (
                    <p className="text-xs text-slate-500">
                      ₹{Number(d.unit_price).toFixed(2)} / {d.pack_size_unit?.startsWith("k") ? "kg" : d.pack_size_unit?.startsWith("l") ? "L" : "unit"}
                    </p>
                  )}
                  {d.product_url && (
                    <a
                      href={d.product_url}
                      target="_blank" rel="noreferrer"
                      className="mt-2 inline-block text-xs text-brand-700 hover:underline"
                    >
                      View on site ↗
                    </a>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="bg-white p-5 rounded-lg border space-y-3">
        <h2 className="font-semibold">Send to WhatsApp</h2>
        <div className="flex flex-wrap items-end gap-2">
          <label className="text-sm">
            <span className="block text-slate-600">Phone (optional, defaults to your profile)</span>
            <input
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+9198xxxxxxxx"
              className="mt-1 px-3 py-2 rounded border border-slate-300 min-w-[220px]"
            />
          </label>
          <button
            onClick={sendWA}
            disabled={busy || !deals.length}
            className="px-4 py-2 rounded-md bg-emerald-600 text-white font-medium hover:bg-emerald-700 disabled:opacity-50"
          >
            📲 Send WhatsApp
          </button>
        </div>
        {sendStatus && <p className="text-sm text-emerald-700">{sendStatus}</p>}
      </div>
    </div>
  );
}

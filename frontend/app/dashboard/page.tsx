"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";

export default function Dashboard() {
  const [me, setMe] = useState<any>(null);
  const [products, setProducts] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        setMe(await api.me());
        setProducts(await api.products());
      } catch (e: any) {
        setError(e.message);
      }
    })();
  }, []);

  if (error) return <p className="text-red-600">{error}</p>;
  if (!me) return <p>Loading…</p>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Hi, {me.full_name || me.email}</h1>
        <p className="text-slate-600">Here's a snapshot of your grocery plan.</p>
      </div>

      <div className="grid sm:grid-cols-3 gap-4">
        <Stat label="Tracked products" value={products.length} />
        <Stat label="Most-purchased" value={products[0]?.canonical_name || "—"} />
        <Stat
          label="Avg cycle"
          value={
            products[0]?.avg_interval_days
              ? `${Math.round(products[0].avg_interval_days)}d`
              : "—"
          }
        />
      </div>

      <div className="flex flex-wrap gap-3">
        <ActionLink href="/upload" label="📤 Upload more orders" />
        <ActionLink href="/predictions" label="📅 Generate predictions" />
        <ActionLink href="/deals" label="💸 Find best deals" />
      </div>

      <section>
        <h2 className="text-lg font-semibold mb-2">Top products</h2>
        <div className="overflow-x-auto rounded-lg border bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-100 text-slate-700">
              <tr>
                <th className="px-4 py-2 text-left">Product</th>
                <th className="px-4 py-2 text-left">Avg pack</th>
                <th className="px-4 py-2 text-left">Times bought</th>
                <th className="px-4 py-2 text-left">Cycle (days)</th>
                <th className="px-4 py-2 text-left">Last bought</th>
              </tr>
            </thead>
            <tbody>
              {products.slice(0, 12).map((p) => (
                <tr key={p.id} className="border-t">
                  <td className="px-4 py-2 font-medium">{p.canonical_name}</td>
                  <td className="px-4 py-2">
                    {p.avg_quantity ? `${p.avg_quantity}${p.base_unit ?? ""}` : "—"}
                  </td>
                  <td className="px-4 py-2">{p.purchase_count}</td>
                  <td className="px-4 py-2">
                    {p.avg_interval_days ? Math.round(p.avg_interval_days) : "—"}
                  </td>
                  <td className="px-4 py-2">{p.last_purchased_at ?? "—"}</td>
                </tr>
              ))}
              {!products.length && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    No products yet — upload your order history to get started.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-lg bg-white p-4 border shadow-sm">
      <div className="text-xs text-slate-500 uppercase tracking-wide">{label}</div>
      <div className="text-xl font-semibold mt-1">{value}</div>
    </div>
  );
}

function ActionLink({ href, label }: { href: string; label: string }) {
  return (
    <Link
      href={href}
      className="px-4 py-2 rounded-md bg-brand-600 text-white text-sm font-medium hover:bg-brand-700"
    >
      {label}
    </Link>
  );
}

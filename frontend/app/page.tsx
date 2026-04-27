import Link from "next/link";

export default function Home() {
  return (
    <section className="text-center py-16">
      <h1 className="text-4xl font-bold tracking-tight">
        Plan your monthly groceries with AI
      </h1>
      <p className="mt-4 text-slate-600 max-w-2xl mx-auto">
        Upload your past orders from Amazon, Blinkit, BigBasket or Reliance
        Retail. We learn what you buy, predict next month, find the best
        prices, and ping you on WhatsApp.
      </p>

      <div className="mt-8 flex justify-center gap-3">
        <Link
          href="/login"
          className="px-5 py-2 rounded-md bg-brand-600 text-white font-medium hover:bg-brand-700"
        >
          Get started
        </Link>
        <Link
          href="/dashboard"
          className="px-5 py-2 rounded-md bg-white border border-slate-300 hover:border-brand-600"
        >
          Go to dashboard
        </Link>
      </div>

      <div className="mt-16 grid sm:grid-cols-2 lg:grid-cols-4 gap-6 text-left">
        {[
          ["📥", "Upload",      "CSV exports + Reliance PDF bills"],
          ["🧠", "Normalize",   "Cluster aliases via fuzzy + embeddings"],
          ["📅", "Predict",     "Monthly quantity & cadence per product"],
          ["💸", "Compare",     "Lowest unit price across 3 platforms"],
        ].map(([icon, title, desc]) => (
          <div key={title} className="rounded-lg bg-white p-5 shadow-sm border">
            <div className="text-2xl">{icon}</div>
            <div className="mt-2 font-semibold">{title}</div>
            <p className="text-sm text-slate-600 mt-1">{desc}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

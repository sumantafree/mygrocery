"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { tokenStore } from "../lib/api";

const LINKS = [
  { href: "/dashboard",   label: "Dashboard"   },
  { href: "/upload",      label: "Upload"      },
  { href: "/predictions", label: "Predictions" },
  { href: "/deals",       label: "Deals"       },
];

export default function Navbar() {
  const [authed, setAuthed] = useState(false);
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => setAuthed(!!tokenStore.get()), [pathname]);

  const logout = () => {
    tokenStore.clear();
    setAuthed(false);
    router.push("/login");
  };

  return (
    <header className="bg-white border-b border-slate-200">
      <div className="mx-auto max-w-6xl px-4 h-14 flex items-center justify-between">
        <Link href="/" className="font-bold text-brand-700">
          🛒 Grocery AI
        </Link>

        <nav className="flex items-center gap-4 text-sm">
          {authed &&
            LINKS.map((l) => (
              <Link
                key={l.href}
                href={l.href}
                className={`hover:text-brand-700 ${
                  pathname === l.href ? "text-brand-700 font-medium" : "text-slate-600"
                }`}
              >
                {l.label}
              </Link>
            ))}
          {authed ? (
            <button
              onClick={logout}
              className="text-sm text-slate-500 hover:text-red-600"
            >
              Logout
            </button>
          ) : (
            <Link href="/login" className="text-brand-700 font-medium">
              Login
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}

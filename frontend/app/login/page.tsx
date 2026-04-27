"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, tokenStore } from "../../lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErr(null);
    try {
      const res =
        mode === "login"
          ? await api.login(email, password)
          : await api.register({ email, password, full_name: fullName, phone });
      tokenStore.set(res.access_token);
      router.push("/dashboard");
    } catch (e: any) {
      setErr(e.message || "Failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto mt-10 bg-white p-8 rounded-lg shadow-sm border">
      <h2 className="text-2xl font-bold mb-1">
        {mode === "login" ? "Welcome back" : "Create account"}
      </h2>
      <p className="text-sm text-slate-500 mb-6">
        {mode === "login" ? "Login to plan your groceries." : "Sign up free."}
      </p>

      <form onSubmit={submit} className="space-y-4">
        <Field label="Email" type="email" value={email} onChange={setEmail} required />
        <Field label="Password" type="password" value={password} onChange={setPassword} required minLength={6} />

        {mode === "register" && (
          <>
            <Field label="Full name" value={fullName} onChange={setFullName} />
            <Field label="WhatsApp phone (e.g. +9198xxxx)" value={phone} onChange={setPhone} />
          </>
        )}

        {err && <p className="text-sm text-red-600">{err}</p>}

        <button
          type="submit"
          disabled={loading}
          className="w-full py-2 rounded-md bg-brand-600 text-white font-medium hover:bg-brand-700 disabled:opacity-50"
        >
          {loading ? "Please wait…" : mode === "login" ? "Login" : "Register"}
        </button>
      </form>

      <button
        onClick={() => setMode(mode === "login" ? "register" : "login")}
        className="block mx-auto mt-4 text-sm text-brand-700 hover:underline"
      >
        {mode === "login" ? "New here? Create an account" : "Already have an account? Login"}
      </button>
    </div>
  );
}

type FieldProps = {
  label: string;
  type?: string;
  value: string;
  onChange: (v: string) => void;
} & Omit<React.InputHTMLAttributes<HTMLInputElement>, "onChange" | "value" | "type">;

function Field({ label, type = "text", value, onChange, ...rest }: FieldProps) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-700">{label}</span>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 block w-full px-3 py-2 rounded-md border border-slate-300 focus:border-brand-600 focus:ring-brand-600 outline-none"
        {...rest}
      />
    </label>
  );
}

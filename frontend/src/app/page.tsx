"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function Home() {
  const [health, setHealth] = useState("loading...");
  useEffect(() => {
    fetch(`${API}/health`)
      .then((r) => r.json())
      .then((d) => setHealth(d.status))
      .catch(() => setHealth("unreachable"));
  }, []);
  return (
    <main className="p-8">
      <h1 className="text-2xl font-semibold">Ninety</h1>
      <p>Backend /health: {health}</p>
      <a href="/data" className="underline">View data</a>
    </main>
  );
}

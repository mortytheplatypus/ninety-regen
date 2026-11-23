"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Row = Record<string, unknown>;

export default function Data() {
  const [tables, setTables] = useState<string[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API}/debug/tables`)
      .then((r) => r.json())
      .then(setTables)
      .catch(() => setError("backend unreachable"));
  }, []);

  function show(name: string) {
    setSelected(name);
    setError("");
    fetch(`${API}/debug/tables/${name}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setRows)
      .catch(() => setError(`failed to load ${name}`));
  }

  const cols = rows[0] ? Object.keys(rows[0]) : [];

  return (
    <main className="p-8">
      <h1 className="text-2xl font-semibold mb-4">Data</h1>
      <div className="flex flex-wrap gap-2 mb-4">
        {tables.map((t) => (
          <button
            key={t}
            onClick={() => show(t)}
            className={`border px-3 py-1 rounded ${t === selected ? "bg-black text-white" : ""}`}
          >
            {t}
          </button>
        ))}
      </div>
      {error && <p className="text-red-600">{error}</p>}
      {selected && !error && (
        <>
          <p className="mb-2">{selected}: {rows.length} rows</p>
          <div className="overflow-x-auto">
            <table className="text-sm border-collapse">
              <thead>
                <tr>{cols.map((c) => <th key={c} className="border px-2 py-1 text-left">{c}</th>)}</tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    {cols.map((c) => (
                      <td key={c} className="border px-2 py-1">
                        {typeof r[c] === "object" && r[c] !== null ? JSON.stringify(r[c]) : String(r[c] ?? "null")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </main>
  );
}

import { useEffect, useState } from "react";
import { apiClient } from "./api/client";
import type { components } from "./api/schema";

type PackSummary = components["schemas"]["PackSummaryOut"];
type CardSummary = components["schemas"]["CardSummaryOut"];
type HealthOut = components["schemas"]["HealthOut"];

const FACTION_BADGE: Record<string, string> = {
  hero: "bg-sky-500/20 text-sky-300 border-sky-500/40",
  aggression: "bg-red-500/20 text-red-300 border-red-500/40",
  justice: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  leadership: "bg-blue-500/20 text-blue-300 border-blue-500/40",
  protection: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  pool: "bg-fuchsia-500/20 text-fuchsia-300 border-fuchsia-500/40",
  basic: "bg-slate-500/20 text-slate-300 border-slate-500/40",
  encounter: "bg-orange-500/20 text-orange-300 border-orange-500/40",
};

export function App() {
  const [health, setHealth] = useState<HealthOut | null>(null);
  const [packs, setPacks] = useState<PackSummary[]>([]);
  const [cards, setCards] = useState<CardSummary[]>([]);
  const [totalCards, setTotalCards] = useState(0);
  const [query, setQuery] = useState("");
  const [sourceFilter, setSourceFilter] = useState<"all" | "official" | "custom">("all");
  const [selectedPack, setSelectedPack] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function loadInitial() {
      const [healthRes, packsRes] = await Promise.all([
        apiClient.GET("/api/v1/health"),
        apiClient.GET("/api/v1/packs"),
      ]);
      if (!active) return;
      if (healthRes.data) setHealth(healthRes.data);
      if (packsRes.data) setPacks(packsRes.data);
      if (healthRes.error || packsRes.error) {
        setError("Unable to reach Django API. Start the backend on port 8000.");
      }
    }
    loadInitial();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    async function loadCards() {
      setLoading(true);
      setError(null);
      const { data, error: reqError } = await apiClient.GET("/api/v1/cards", {
        params: {
          query: {
            q: query.trim() || undefined,
            pack: selectedPack || undefined,
            official_only: sourceFilter === "official",
            custom_only: sourceFilter === "custom",
            page: 1,
            page_size: 48,
          },
        },
      });
      if (!active) return;
      if (reqError) {
        setError("Failed to fetch cards from /api/v1/cards.");
      } else if (data) {
        setCards(data.items);
        setTotalCards(data.total);
      }
      setLoading(false);
    }
    loadCards();
    return () => {
      active = false;
    };
  }, [query, selectedPack, sourceFilter]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-red-600 font-black tracking-tight text-white shadow">
              MC
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight">MCCCDB v2</h1>
              <p className="text-xs text-slate-400">
                Marvel Champions Custom Content Deck Builder
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3 text-xs">
            {health ? (
              <span className="rounded-full border border-emerald-500/40 bg-emerald-500/10 px-3 py-1 text-emerald-300">
                API OK · {health.packs_count} packs · {health.cards_count} cards
              </span>
            ) : (
              <span className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1 text-slate-400">
                Connecting...
              </span>
            )}
            <a
              href="/api/v1/docs"
              className="rounded-lg border border-slate-700 px-3 py-1.5 font-medium text-slate-200 hover:border-slate-500"
            >
              OpenAPI Docs
            </a>
            <a
              href="/admin/"
              className="rounded-lg bg-slate-800 px-3 py-1.5 font-medium text-slate-200 hover:bg-slate-700"
            >
              Admin
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        <section className="mb-6 flex flex-wrap items-center gap-3">
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search cards by name, trait, or text..."
            className="min-w-64 flex-1 rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-red-500 focus:outline-none"
          />

          <select
            value={selectedPack}
            onChange={(e) => setSelectedPack(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-200 focus:border-red-500 focus:outline-none"
          >
            <option value="">All Packs ({packs.length})</option>
            {packs.map((pack) => (
              <option key={pack.code} value={pack.code}>
                {pack.is_official ? "" : "[Custom] "}
                {pack.name}
              </option>
            ))}
          </select>

          <div className="flex overflow-hidden rounded-lg border border-slate-700 text-xs font-medium">
            {(["all", "official", "custom"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setSourceFilter(mode)}
                className={`px-3 py-2 capitalize transition ${
                  sourceFilter === mode
                    ? "bg-red-600 text-white"
                    : "bg-slate-900 text-slate-300 hover:bg-slate-800"
                }`}
              >
                {mode}
              </button>
            ))}
          </div>
        </section>

        {error && (
          <div className="mb-6 rounded-lg border border-red-500/40 bg-red-500/10 p-4 text-sm text-red-200">
            {error}
          </div>
        )}

        <div className="mb-4 flex items-center justify-between text-xs text-slate-400">
          <span>
            Showing {cards.length} of {totalCards} cards
          </span>
          <span>Phase 1 Scaffold · Typed OpenAPI Client Active</span>
        </div>

        {loading ? (
          <p className="py-12 text-center text-sm text-slate-400">Loading cards...</p>
        ) : cards.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
            <p className="text-sm font-medium text-slate-200">No cards found yet.</p>
            <p className="mt-2 text-xs text-slate-400">
              Import official or custom JSON data with{" "}
              <code className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-200">
                uv run python manage.py import_marvelsdb /path/to/marvelsdb-json-data
              </code>
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {cards.map((card) => (
              <article
                key={card.code}
                className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/70 p-4 transition hover:border-slate-600"
              >
                <div>
                  <div className="mb-2 flex items-start justify-between gap-2">
                    <div>
                      <h2 className="font-semibold text-slate-100">
                        {card.is_unique ? "✦ " : ""}
                        {card.name}
                      </h2>
                      {card.subname && (
                        <p className="text-xs text-slate-400">{card.subname}</p>
                      )}
                    </div>
                    <span
                      className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                        FACTION_BADGE[card.faction_code] ?? FACTION_BADGE.basic
                      }`}
                    >
                      {card.faction_name}
                    </span>
                  </div>
                  <p className="mb-2 text-xs text-slate-400">
                    {card.type_name}
                    {card.cost !== null && card.cost !== undefined
                      ? ` · Cost ${card.cost}`
                      : ""}
                    {card.traits ? ` · ${card.traits}` : ""}
                  </p>
                  {card.text && (
                    <p className="line-clamp-3 text-xs leading-relaxed text-slate-300">
                      {card.text}
                    </p>
                  )}
                </div>
                <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-2 text-[11px] text-slate-500">
                  <span>{card.pack_name}</span>
                  <span className="font-mono">{card.code}</span>
                </div>
              </article>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;

import type { LucideIcon } from "lucide-react";

// One colour per section, shared by the tab and its card so the two read as a pair.
export const TONES = {
  issues: { band: "bg-rose-50", text: "text-rose-900", edge: "border-rose-400" },
  todos: { band: "bg-violet-50", text: "text-violet-900", edge: "border-violet-400" },
  rocks: { band: "bg-amber-50", text: "text-amber-900", edge: "border-amber-400" },
} as const;

export type Tone = keyof typeof TONES;

/** A titled card: the title sits on a lightly tinted band, the content below it. */
export function SectionCard({
  tone,
  icon: Icon,
  title,
  aside,
  neutral,
  children,
}: {
  tone: Tone;
  icon: LucideIcon;
  title: React.ReactNode;
  aside?: React.ReactNode;
  /** Neutral header band instead of the tone's tint. */
  neutral?: boolean;
  children: React.ReactNode;
}) {
  const t = TONES[tone];
  return (
    <section className="overflow-hidden rounded-lg border">
      <div className={`flex flex-wrap items-center justify-between gap-2 border-b px-4 py-2.5 ${neutral ? "bg-muted/50" : t.band}`}>
        <h2 className={`flex items-center gap-2 font-semibold ${neutral ? "text-foreground" : t.text}`}>
          <Icon className="size-4" aria-hidden />
          {title}
        </h2>
        {aside}
      </div>
      <div className="space-y-3 p-4">{children}</div>
    </section>
  );
}

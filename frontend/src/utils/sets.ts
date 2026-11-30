// Formato de series: "20/lado×10", "6,8×12 + 4,5×8" (dropset), "11,3×?" (reps sin anotar)

export const formatNum = (n: number): string =>
  Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100).replace(".", ",");

/** Convierte "22,5" o "22.5" en número; null si está vacío o no es válido. */
export const parseNum = (s: string): number | null => {
  const t = s.trim().replace(",", ".");
  if (t === "") return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
};

interface SetLike {
  weight: number;
  per_side: boolean;
  reps: number | null;
  drop_index: number;
  set_number: number;
  to_failure?: boolean;
}

export const formatSet = (s: SetLike): string =>
  `${formatNum(s.weight)}${s.per_side ? "/lado" : ""}×${s.reps == null ? "?" : formatNum(s.reps)}`;

/** Agrupa series principales con sus bajadas: [[serie, drop1, drop2], ...] en orden. */
export const groupBySetNumber = <T extends SetLike>(sets: T[]): T[][] => {
  const groups = new Map<number, T[]>();
  for (const s of sets) {
    if (!groups.has(s.set_number)) groups.set(s.set_number, []);
    groups.get(s.set_number)!.push(s);
  }
  return [...groups.values()].map((g) => [...g].sort((a, b) => a.drop_index - b.drop_index));
};

/** "36×14, 36×12 + 20×6" */
export const formatSets = (sets: SetLike[]): string =>
  groupBySetNumber(sets)
    .map((g) => g.map(formatSet).join(" + ") + (g[0].to_failure ? " (fallo)" : ""))
    .join(", ");

export const formatRange = (min: number, max: number): string => (min === max ? `${min}` : `${min}-${max}`);

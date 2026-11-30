// Fechas en formato YYYY-MM-DD según la hora LOCAL del usuario.
// `toISOString()` usa UTC: en España, entre las 00:00 y la 01:00/02:00, devolvería el día anterior.

export const toLocalDateString = (d: Date): string => {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
};

export const todayLocal = (): string => toLocalDateString(new Date());

/** Suma días a una fecha YYYY-MM-DD sin pasar por UTC. */
export const addDays = (dateStr: string, days: number): string => {
  const [y, m, d] = dateStr.split("-").map(Number);
  return toLocalDateString(new Date(y, m - 1, d + days));
};

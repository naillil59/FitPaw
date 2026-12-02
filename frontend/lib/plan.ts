export type Exercise = {
    exercise_id: string;
    name: string;
    muscle_group: string;
    equipment: string[];
    sets: number;
    reps: string;
    estimated_minutes: number;
  };
  export type Warmup = { name: string; estimated_minutes: number };
  export type PlanDay = {
    date: string;
    day: string;
    type: string;
    focus: string;
    estimated_minutes: number;
    exercises: Exercise[];
    warmups?: Warmup[];
  };
  export type Plan = {
    name?: string;
    generator?: string;
    week_start: string;
    days: PlanDay[];
    disclaimer?: string;
  };
  
  const DEFAULT_WARMUP: Warmup = { name: "Stretch", estimated_minutes: 5 };
  
  // The generator doesn't send warm-ups, so give every workout day a 5-min stretch
  export function withWarmups(plan: Plan): Plan {
    return {
      ...plan,
      days: plan.days.map((d) => ({
        ...d,
        warmups: d.warmups ?? (d.exercises.length > 0 ? [DEFAULT_WARMUP] : []),
      })),
    };
  }
  
  // "full_body" -> "Full Body" (leaves "Full Body" unchanged)
  export const formatFocus = (focus: string) =>
    focus.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  
  export const sumMinutes = (items: { estimated_minutes: number }[]) =>
    items.reduce((t, i) => t + i.estimated_minutes, 0);
  
  // Uses `name` because exercise_id is snake_case ("barbell_back_squat").
  // To show the id instead, swap e.name for e.exercise_id here.
  export const exerciseLine = (e: Exercise) =>
    `${e.name} | ${e.sets} x ${e.reps} | ${e.estimated_minutes} min`;
  export const warmupLine = (w: Warmup) => `${w.name} | ${w.estimated_minutes} min`;
  
  // Parse "2026-12-07" as a local date. new Date("2026-12-07") is UTC and can show the previous day.
  const parseIso = (iso: string) => {
    const [y, m, d] = iso.split("-").map(Number);
    return new Date(y, m - 1, d);
  };
  export const formatDate = (iso: string) =>
    parseIso(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
  export const todayIso = () => {
    const n = new Date();
    return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, "0")}-${String(n.getDate()).padStart(2, "0")}`;
  };
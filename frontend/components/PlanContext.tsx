import { ReactNode, createContext, useCallback, useContext, useState } from "react";
import type { Mood } from "../constants/animals";
import { todayIso } from "../lib/plan";
import type { Plan, PlanDay } from "../lib/plan";

export type Completion = { date: string; dayIndex: number; focus: string };

type Ctx = {
  plan: Plan | null; // the saved plan shown on the Workout tab
  draft: Plan | null; // the plan being created or edited
  setDraft: (p: Plan | null) => void;
  updateDraftDay: (index: number, patch: Partial<PlanDay>) => void;
  savePlan: (name: string) => void; // draft -> plan
  clearPlan: () => void; // also clears completions (used on logout)
  completions: Completion[];
  completedToday: boolean;
  completeWorkout: (dayIndex: number) => void;
};

const PlanContext = createContext<Ctx | null>(null);

export function PlanProvider({ children }: { children: ReactNode }) {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [draft, setDraft] = useState<Plan | null>(null);
  const [completions, setCompletions] = useState<Completion[]>([]);

  const updateDraftDay = useCallback((index: number, patch: Partial<PlanDay>) => {
    setDraft((d) =>
      d ? { ...d, days: d.days.map((day, i) => (i === index ? { ...day, ...patch } : day)) } : d
    );
  }, []);

  const savePlan = (name: string) => {
    if (draft) setPlan({ ...draft, name });
    setDraft(null);
  };

  const clearPlan = useCallback(() => {
    setPlan(null);
    setDraft(null);
    setCompletions([]);
  }, []);

  // One completion per calendar day. This is where the database insert goes later.
  const completeWorkout = (dayIndex: number) => {
    const date = todayIso();
    setCompletions((list) =>
      list.some((c) => c.date === date)
        ? list
        : [...list, { date, dayIndex, focus: plan?.days[dayIndex]?.focus ?? "" }]
    );
  };

  const completedToday = completions.some((c) => c.date === todayIso());

  return (
    <PlanContext.Provider
      value={{
        plan, draft, setDraft, updateDraftDay, savePlan, clearPlan,
        completions, completedToday, completeWorkout,
      }}
    >
      {children}
    </PlanContext.Provider>
  );
}

export function usePlan() {
  const ctx = useContext(PlanContext);
  if (!ctx) throw new Error("usePlan must be used inside PlanProvider");
  return ctx;
}

// Happy if a workout was completed today, otherwise normal
export function usePetMood(): Mood {
  const { completedToday } = usePlan();
  return completedToday ? "happy" : "normal";
}
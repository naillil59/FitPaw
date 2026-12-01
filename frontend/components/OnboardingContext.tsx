import { createContext, ReactNode, useContext, useState } from "react";

export type Units = "imperial" | "metric";

export type OnboardingData = {
  gender: string | null;
  units: Units;
  heightFt: string;
  heightIn: string;
  heightCm: string;
  birthMonth: string;
  birthDay: string;
  birthYear: string;
  weight: string;
  activity: string | null;
  equipment: string | null;
  goals: string[];
  focusAreas: string[];
};

const initial: OnboardingData = {
  gender: null,
  units: "imperial",
  heightFt: "",
  heightIn: "",
  heightCm: "",
  birthMonth: "",
  birthDay: "",
  birthYear: "",
  weight: "",
  activity: null,
  equipment: null,
  goals: [],
  focusAreas: [],
};

type Ctx = {
  data: OnboardingData;
  update: (patch: Partial<OnboardingData>) => void;
};

const OnboardingContext = createContext<Ctx | null>(null);

export function OnboardingProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState(initial);
  const update = (patch: Partial<OnboardingData>) => setData((d) => ({ ...d, ...patch }));
  return <OnboardingContext.Provider value={{ data, update }}>{children}</OnboardingContext.Provider>;
}

export function useOnboarding() {
  const ctx = useContext(OnboardingContext);
  if (!ctx) throw new Error("useOnboarding must be used inside OnboardingProvider");
  return ctx;
}
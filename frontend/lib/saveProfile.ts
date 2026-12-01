import { supabase } from "./supabase";
import type { OnboardingData } from "../components/OnboardingContext";
import { ageFromIso, toIsoDate } from "./birthdate";

// Codes and values the existing table expects (agree on these with your teammate)
const ACTIVITY_LEVEL: Record<string, number> = { sedentary: 1, moderate: 2, active: 3 };
const EQUIPMENT: Record<string, string> = { none: "none", weights: "free_weights", gym: "machines" };

export async function saveProfile(d: OnboardingData): Promise<{ error: string | null }> {
  const { data: userData, error: userError } = await supabase.auth.getUser();
  const user = userData.user;
  if (userError || !user) {
    return { error: "You need to be signed in to save your profile." };
  }

  const birth = toIsoDate(d.birthYear, d.birthMonth, d.birthDay);
  if (!birth) return { error: "Please enter a valid birthday." };

  const imperial = d.units === "imperial";
  const totalInches = imperial
    ? (Number(d.heightFt) || 0) * 12 + (Number(d.heightIn) || 0)
    : Number(d.heightCm) / 2.54;
  const weightLb = imperial ? Number(d.weight) : Number(d.weight) * 2.20462;

  const { error } = await supabase.from("Fitness").upsert(
    {
      id: user.id,
      Name: user.email?.split("@")[0] ?? "Friend", // placeholder until we collect a name
      Gender: d.gender === "male" ? true : d.gender === "female" ? false : null,
      Age: ageFromIso(birth),
      "Weight (lb)": Math.round(weightLb),
      "Height (in)": Math.round(totalInches * 10) / 10,
      "Activity Level": d.activity ? ACTIVITY_LEVEL[d.activity] : null,
      Goals: d.goals.join(","),
      "Focus Areas": d.focusAreas.join(","),
      equipment: d.equipment ? EQUIPMENT[d.equipment] : null,
    },
    { onConflict: "id" }
  );

  return { error: error?.message ?? null };
}
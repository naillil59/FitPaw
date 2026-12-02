import { supabase } from "./supabase";
import { Plan, withWarmups } from "./plan";
import mock from "../constants/mockPlan.json";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

export async function generatePlan(): Promise<{ plan: Plan | null; error: string | null }> {
  // No backend URL set: use the sample plan so the UI can be built and tested
  if (!API_URL) return { plan: withWarmups(mock as unknown as Plan), error: null };

  try {
    const { data } = await supabase.auth.getSession();
    // TODO: confirm the route, HTTP method, and auth header with the backend
    const res = await fetch(`${API_URL}/plan/generate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(data.session ? { Authorization: `Bearer ${data.session.access_token}` } : {}),
      },
    });
    if (!res.ok) return { plan: null, error: `Server error (${res.status}).` };
    return { plan: withWarmups((await res.json()) as Plan), error: null };
  } catch {
    return { plan: null, error: "Could not reach the server." };
  }
}
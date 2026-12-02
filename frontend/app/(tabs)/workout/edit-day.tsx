import { useState } from "react";
import { ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import AppText from "../../../components/AppText";
import AppInput from "../../../components/AppInput";
import PillButton from "../../../components/PillButton";
import PlanRow from "../../../components/PlanRow";
import { usePlan } from "../../../components/PlanContext";
import { useScale } from "../../../components/PhoneFrame";
import { SPACE } from "../../../constants/layout";
import { exerciseLine, formatFocus, sumMinutes, warmupLine } from "../../../lib/plan";

export default function EditDay() {
  const s = useScale();
  const router = useRouter();
  const { index } = useLocalSearchParams<{ index: string }>();
  const i = Number(index);
  const { draft, updateDraftDay } = usePlan();
  const day = draft?.days[i];

  const [name, setName] = useState(day ? formatFocus(day.focus) : "");
  const [warmups, setWarmups] = useState(day?.warmups ?? []);
  const [exercises, setExercises] = useState(day?.exercises ?? []);

  if (!day) {
    return (
      <SafeAreaView edges={["top"]} className="flex-1 items-center justify-center bg-ivory">
        <AppText className="text-body text-black" style={{ marginBottom: s(SPACE.m) }}>
          Day not found.
        </AppText>
        <PillButton label="Back" onPress={() => router.back()} />
      </SafeAreaView>
    );
  }

  const handleSave = () => {
    // Take the removed items' minutes off the day's total
    const removed =
      sumMinutes(day.exercises) + sumMinutes(day.warmups ?? []) - sumMinutes(exercises) - sumMinutes(warmups);
    updateDraftDay(i, {
      focus: name.trim() || day.focus,
      exercises,
      warmups,
      estimated_minutes: day.estimated_minutes - removed,
    });
    router.back();
  };

  return (
    <SafeAreaView edges={["top"]} className="flex-1 bg-ivory">
      <ScrollView
        contentContainerStyle={{ padding: s(SPACE.m), paddingBottom: s(SPACE.xl) }}
        keyboardShouldPersistTaps="handled"
      >
        <AppText className="font-nunito-bold text-header text-black" style={{ marginBottom: s(SPACE.m) }}>
          Day {i + 1}
        </AppText>

        <AppInput placeholder="Name:" value={name} onChangeText={setName} maxLength={30} />

        {warmups.length > 0 ? (
          <>
            <AppText
              className="font-nunito-bold text-body text-black"
              style={{ marginTop: s(SPACE.l), marginBottom: s(SPACE.s) }}
            >
              Warm-Up
            </AppText>
            <View style={{ gap: s(SPACE.s) }}>
              {warmups.map((w, k) => (
                <PlanRow
                  key={`${w.name}-${k}`}
                  label={warmupLine(w)}
                  colorIndex={2 + k}
                  onRemove={() => setWarmups(warmups.filter((_, n) => n !== k))}
                />
              ))}
            </View>
          </>
        ) : null}

        {exercises.length > 0 ? (
          <>
            <AppText
              className="font-nunito-bold text-body text-black"
              style={{ marginTop: s(SPACE.l), marginBottom: s(SPACE.s) }}
            >
              Exercises
            </AppText>
            <View style={{ gap: s(SPACE.s) }}>
              {exercises.map((e, k) => (
                <PlanRow
                  key={`${e.exercise_id}-${k}`}
                  label={exerciseLine(e)}
                  colorIndex={k}
                  onRemove={() => setExercises(exercises.filter((_, n) => n !== k))}
                />
              ))}
            </View>
          </>
        ) : null}

        {warmups.length === 0 && exercises.length === 0 ? (
          <AppText className="text-center text-small text-black" style={{ marginTop: s(SPACE.l) }}>
            Nothing scheduled for this day.
          </AppText>
        ) : null}

        <View className="flex-row justify-center" style={{ gap: s(SPACE.m), marginTop: s(SPACE.xl) }}>
          <PillButton label="Save" tone="green" width={130} onPress={handleSave} />
          <PillButton label="Cancel" tone="pink" width={130} onPress={() => router.back()} />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
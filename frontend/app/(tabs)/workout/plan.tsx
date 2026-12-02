import { useState } from "react";
import { Image, Pressable, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import AppText from "../../../components/AppText";
import PillButton from "../../../components/PillButton";
import PlanRow from "../../../components/PlanRow";
import { usePetMood, usePlan } from "../../../components/PlanContext";
import { useScale } from "../../../components/PhoneFrame";
import { ANIMALS } from "../../../constants/animals";
import { ICON, MASCOT_SIZE, RADIUS, SPACE } from "../../../constants/layout";
import { supabase } from "../../../lib/supabase";
import { exerciseLine, formatDate, formatFocus, todayIso, warmupLine } from "../../../lib/plan";


export default function PlanDetail() {
    const s = useScale();
    const router = useRouter();
    const { index } = useLocalSearchParams<{ index: string }>();
    const { plan, clearPlan, completeWorkout, completedToday } = usePlan();
    const mood = usePetMood();
    const [started, setStarted] = useState(false);
    const day = plan?.days[Number(index)];

    const handleToggle = () => {
        if (!started) {
            setStarted(true);
            return;
        }
        completeWorkout(Number(index)); // Stop Workout counts as finishing
        setStarted(false);
    };

    const handleLogout = async () => {
        await supabase.auth.signOut();
        clearPlan();
        router.replace("/");
    };

    if (!day) {
        return (
            <SafeAreaView edges={["top"]} className="flex-1 items-center justify-center bg-ivory">
                <AppText className="text-body text-black" style={{ marginBottom: s(SPACE.m) }}>
                    No plan for this day.
                </AppText>
                <PillButton label="Back" onPress={() => router.back()} />
            </SafeAreaView>
        );
    }

    const warmups = day.warmups ?? [];
    const isRest = day.exercises.length === 0;
    const title = day.date === todayIso() ? "Today's Workout" : `${day.day}'s Workout`;
    const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;
    const summary = isRest
        ? "Rest day"
        : `${plural(warmups.length, "warmup")} • ${plural(day.exercises.length, "exercise")}`;

    return (
        <SafeAreaView edges={["top"]} className="flex-1 bg-ivory">
            <ScrollView contentContainerStyle={{ padding: s(SPACE.m), paddingBottom: s(SPACE.xl) }}>
                <View className="flex-row items-start justify-between">
                    <View>
                        <AppText className="font-nunito-bold text-header text-black">{title}</AppText>
                        <AppText className="text-small text-black">{formatDate(day.date)}</AppText>
                    </View>
                    <Pressable onPress={handleLogout} hitSlop={12} accessibilityLabel="Log out">
                        <Ionicons name="log-out-outline" size={s(ICON.m)} color="#000000" />
                    </Pressable>
                </View>

                <View
                    className="flex-row items-center bg-mint-light"
                    style={{
                        marginTop: s(SPACE.m),
                        padding: s(SPACE.m),
                        gap: s(SPACE.m),
                        borderRadius: s(RADIUS.s),
                    }}
                >
                    <Image
                        source={ANIMALS.chick[mood]}
                        resizeMode="contain"
                        style={{ width: s(MASCOT_SIZE), height: s(MASCOT_SIZE) }}
                    />
                    <View className="flex-1">
                        <AppText className="font-nunito-bold text-header text-black">{formatFocus(day.focus)}</AppText>
                        <AppText className="text-small text-black">{summary}</AppText>
                    </View>
                </View>

                {!isRest ? (
                    <View className="items-center" style={{ marginVertical: s(SPACE.l), gap: s(SPACE.s) }}>
                        <PillButton
                            label={started ? "Stop Workout" : "Start Workout"}
                            tone={started ? "pink" : "green"}
                            pill={false}
                            width={200}
                            disabled={completedToday}
                            onPress={handleToggle}
                        />
                        {completedToday ? (
                            <AppText className="text-center text-small text-black">
                                Workout done for today. Come back tomorrow!
                            </AppText>
                        ) : null}
                    </View>
                ) : null}

                {warmups.length > 0 ? (
                    <>
                        <AppText
                            className="font-nunito-bold text-body text-black"
                            style={{ marginBottom: s(SPACE.s), marginTop: isRest ? s(SPACE.l) : 0 }}
                        >
                            Warm Up
                        </AppText>
                        <View style={{ gap: s(SPACE.s) }}>
                            {warmups.map((w, k) => (
                                <PlanRow key={`${w.name}-${k}`} label={warmupLine(w)} colorIndex={2 + k} />
                            ))}
                        </View>
                    </>
                ) : null}

                {!isRest ? (
                    <>
                        <AppText
                            className="font-nunito-bold text-body text-black"
                            style={{ marginTop: s(SPACE.l), marginBottom: s(SPACE.s) }}
                        >
                            Exercises
                        </AppText>
                        <View style={{ gap: s(SPACE.s) }}>
                            {day.exercises.map((e, k) => (
                                <PlanRow key={`${e.exercise_id}-${k}`} label={exerciseLine(e)} colorIndex={k} />
                            ))}
                        </View>
                    </>
                ) : null}
            </ScrollView>
        </SafeAreaView>
    );
}
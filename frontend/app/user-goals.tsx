import { useState } from "react";
import { Pressable, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { ReactNode } from "react";
import AppText from "../components/AppText";
import ChipGroup, { toggleValue } from "../components/ChipGroup";
import { useOnboarding } from "../components/OnboardingContext";
import { useScale } from "../components/PhoneFrame";
import { CONTROL_HEIGHT, PRIMARY_BUTTON_WIDTH, RADIUS, SPACE } from "../constants/layout";
import { saveProfile } from "../lib/saveProfile";
import BackButton from "../components/BackButton";

const GOALS = [
    { label: "Build Muscle", value: "build_muscle" },
    { label: "Weight Loss", value: "lose_fat" },
    { label: "Stay Healthy", value: "general_fitness" },
    { label: "Tone Up", value: "tone_up" },
    { label: "Get Stronger", value: "build_strength" },
    { label: "Endurance", value: "improve_endurance" },
];
const FOCUS = [
    { label: "Core", value: "core" },
    { label: "Legs", value: "legs" },
    { label: "Chest", value: "chest" },
    { label: "Arms", value: "arms" },
    { label: "Back", value: "back" },
    { label: "Other", value: "other" },
];

function Label({ children }: { children: ReactNode }) {
    const s = useScale();
    return (
        <AppText
            className="font-nunito-bold text-small text-black"
            style={{ marginTop: s(SPACE.l), marginBottom: s(SPACE.s) }}
        >
            {children}
        </AppText>
    );
}

export default function UserGoals() {
    const s = useScale();
    const router = useRouter();
    const { data, update } = useOnboarding();
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const handleFinish = async () => {
        if (data.goals.length === 0) {
            setMessage("Pick at least one goal.");
            return;
        }
        setLoading(true);
        setMessage("");

        const { error } = await saveProfile(data);

        setLoading(false);
        if (error) {
            setMessage(error);
        } else {
            router.replace("/home");
        }
    };

    return (
        <View className="flex-1 bg-ivory">
            <SafeAreaView className="flex-1">
                <ScrollView contentContainerStyle={{ padding: s(SPACE.l), paddingTop: s(SPACE.xl) }}>
                    <AppText className="text-center font-nunito-bold text-header text-black">Your Goals</AppText>

                    <Label>Goal(s)</Label>
                    <ChipGroup
                        options={GOALS}
                        columns={2}
                        selected={data.goals}
                        onToggle={(v) => update({ goals: toggleValue(data.goals, v) })}
                    />

                    <Label>Focus Areas</Label>
                    <ChipGroup
                        options={FOCUS}
                        columns={2}
                        selected={data.focusAreas}
                        onToggle={(v) => update({ focusAreas: toggleValue(data.focusAreas, v) })}
                    />
                </ScrollView>

                <View className="items-center" style={{ paddingBottom: s(SPACE.l), paddingTop: s(SPACE.s) }}>
                    {message ? (
                        <AppText className="text-small" style={{ marginBottom: s(SPACE.s) }}>
                            {message}
                        </AppText>
                    ) : null}
                    <Pressable
                        onPress={handleFinish}
                        disabled={loading}
                        className="items-center justify-center bg-mint-dark active:opacity-80"
                        style={{
                            width: s(PRIMARY_BUTTON_WIDTH),
                            height: s(CONTROL_HEIGHT),
                            borderRadius: s(RADIUS.m),
                            opacity: loading ? 0.6 : 1,
                        }}
                    >
                        <AppText className="font-nunito-bold text-body text-white">
                            {loading ? "Saving..." : "Get Started"}
                        </AppText>
                    </Pressable>
                </View>
            </SafeAreaView>
            <BackButton />
        </View>
    );
}
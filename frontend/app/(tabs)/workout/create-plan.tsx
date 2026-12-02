import { useEffect, useState } from "react";
import { Image, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import AppText from "../../../components/AppText";
import AppInput from "../../../components/AppInput";
import DayList from "../../../components/DayList";
import PillButton from "../../../components/PillButton";
import { usePlan } from "../../../components/PlanContext";
import { useScale } from "../../../components/PhoneFrame";
import { ANIMALS } from "../../../constants/animals";
import { MASCOT_SIZE, SPACE } from "../../../constants/layout";
import { generatePlan } from "../../../lib/api";

export default function CreatePlan() {
  const s = useScale();
  const router = useRouter();
  const { draft, setDraft, savePlan } = usePlan();
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  // Start each visit with an empty draft
  useEffect(() => {
    setDraft(null);
  }, [setDraft]);

  const handleGenerate = async () => {
    setLoading(true);
    setMessage("");
    const { plan, error } = await generatePlan();
    setLoading(false);
    if (error || !plan) setMessage(error ?? "Could not generate a plan.");
    else setDraft(plan);
  };

  const handleSave = () => {
    if (!draft) {
      setMessage("Generate a plan first.");
      return;
    }
    if (!name.trim()) {
      setMessage("Give your plan a name.");
      return;
    }
    savePlan(name.trim());
    router.back();
  };

  const handleCancel = () => {
    setDraft(null);
    router.back();
  };

  return (
    <SafeAreaView edges={["top"]} className="flex-1 bg-ivory">
      <ScrollView
        contentContainerStyle={{ padding: s(SPACE.m), paddingBottom: s(SPACE.xl) }}
        keyboardShouldPersistTaps="handled"
      >
        <AppText className="font-nunito-bold text-header text-black" style={{ marginBottom: s(SPACE.m) }}>
          Create Your Plan
        </AppText>

        <AppInput placeholder="Name:" value={name} onChangeText={setName} maxLength={30} />

        <View className="flex-row items-center" style={{ marginVertical: s(SPACE.m), gap: s(SPACE.m) }}>
          <Image
            source={ANIMALS.chick.normal}
            resizeMode="contain"
            style={{ width: s(MASCOT_SIZE), height: s(MASCOT_SIZE) }}
          />
          <AppText className="flex-1 text-small text-black">
            {"Make sure you're taking rest days!"}
          </AppText>
        </View>

        <View className="items-center" style={{ marginBottom: s(SPACE.m) }}>
          <PillButton
            label={loading ? "Generating..." : "Generate Plan"}
            tone="yellow"
            size="sm"
            width={160}
            disabled={loading}
            onPress={handleGenerate}
          />
        </View>

        <DayList
          days={draft?.days}
          onPressDay={(i) =>
            router.push({ pathname: "/workout/edit-day", params: { index: String(i) } })
          }
        />

        {message ? (
          <AppText className="text-center text-small text-black" style={{ marginTop: s(SPACE.m) }}>
            {message}
          </AppText>
        ) : null}

        <View className="flex-row justify-center" style={{ gap: s(SPACE.m), marginTop: s(SPACE.l) }}>
          <PillButton label="Save" tone="green" width={130} onPress={handleSave} />
          <PillButton label="Cancel" tone="pink" width={130} onPress={handleCancel} />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
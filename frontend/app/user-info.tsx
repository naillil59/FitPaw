import { useState } from "react";
import { Pressable, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { ReactNode } from "react";
import AppText from "../components/AppText";
import AppInput from "../components/AppInput";
import ChipGroup from "../components/ChipGroup";
import { useOnboarding } from "../components/OnboardingContext";
import { useScale } from "../components/PhoneFrame";
import { CONTROL_HEIGHT, PRIMARY_BUTTON_WIDTH, RADIUS, SPACE } from "../constants/layout";
import Dropdown, { range } from "../components/Dropdown";
import { MONTHS, toIsoDate, ageFromIso } from "../lib/birthdate";

const GENDERS = [
  { label: "Male", value: "male" },
  { label: "Female", value: "female" },
  { label: "Other", value: "other" },
];
const UNITS = [
  { label: "Imperial", value: "imperial" },
  { label: "Metric", value: "metric" },
];
const ACTIVITY = [
  { label: "Sedentary", value: "sedentary" },
  { label: "Moderate", value: "moderate" },
  { label: "Active", value: "active" },
];
const EQUIPMENT = [
  { label: "None", value: "none" },
  { label: "Weights", value: "weights" },
  { label: "Gym", value: "gym" },
];

const FEET = range(3, 7);
const INCHES = range(0, 11);
const CM = range(120, 230);
const DAYS = range(1, 31);
const YEARS = range(new Date().getFullYear(), new Date().getFullYear() - 100);

const digits = (t: string) => t.replace(/[^0-9]/g, "");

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

export default function UserInfo() {
  const s = useScale();
  const router = useRouter();
  const { data, update } = useOnboarding();
  const [message, setMessage] = useState("");

  const imperial = data.units === "imperial";

  const handleNext = () => {
    const heightOk = imperial ? data.heightFt !== "" : data.heightCm !== "";
    if (!data.gender || !heightOk || !data.weight || !data.activity || !data.equipment) {
      setMessage("Please fill in every section.");
      return;
    }
    const birth = toIsoDate(data.birthYear, data.birthMonth, data.birthDay);
    if (!birth) {
      setMessage("Please enter a valid birthday.");
      return;
    }
    if (!data.weight || Number(data.weight) <= 0) {
        setMessage("Please enter your weight.");
        return;
    }
    setMessage("");
    router.push("/user-goals");
  };

  return (
    <SafeAreaView className="flex-1 bg-ivory">
      <ScrollView
        contentContainerStyle={{ padding: s(SPACE.l), paddingTop: s(SPACE.xl) }}
        keyboardShouldPersistTaps="handled"
      >
        <AppText className="text-center font-nunito-bold text-header text-black">
          Tell us about yourself
        </AppText>

        <Label>Gender</Label>
        <ChipGroup
          options={GENDERS}
          selected={data.gender ? [data.gender] : []}
          onToggle={(v) => update({ gender: v })}
        />

        <Label>Measurement System</Label>
        <ChipGroup
          options={UNITS}
          columns={2}
          selected={[data.units]}
          onToggle={(v) => update({ units: v as "imperial" | "metric" })}
        />

        <Label>Height</Label>
        {imperial ? (
            <View className="flex-row" style={{ gap: s(SPACE.m) }}>
                <View className="flex-1">
                    <Dropdown placeholder="ft" value={data.heightFt} items={FEET} onChange={(v) => update({ heightFt: v })} />
                </View>
                <View className="flex-1">
                    <Dropdown placeholder="in" value={data.heightIn} items={INCHES} onChange={(v) => update({ heightIn: v })} />
                </View>
            </View>
        ) : (
        <Dropdown placeholder="cm" value={data.heightCm} items={CM} onChange={(v) => update({ heightCm: v })} />
        )}

        <Label>Birthday</Label>
        <View className="flex-row" style={{ gap: s(SPACE.s) }}>
            <View style={{ flex: 2 }}>
                <Dropdown placeholder="Month" value={data.birthMonth} items={MONTHS} onChange={(v) => update({ birthMonth: v })} />
            </View>
            <View style={{ flex: 1 }}>
                <Dropdown placeholder="Day" value={data.birthDay} items={DAYS} onChange={(v) => update({ birthDay: v })} />
            </View>
            <View style={{ flex: 1.3 }}>
                <Dropdown placeholder="Year" value={data.birthYear} items={YEARS} onChange={(v) => update({ birthYear: v })} />
            </View>
        </View>

        <Label>Weight</Label>
        <AppInput
            placeholder={imperial ? "lbs" : "kg"}
            value={data.weight}
            onChangeText={(t) => update({ weight: digits(t) })}
            keyboardType="number-pad"
            maxLength={3}
        />

        <Label>Activity Level</Label>
        <ChipGroup
          options={ACTIVITY}
          selected={data.activity ? [data.activity] : []}
          onToggle={(v) => update({ activity: v })}
        />

        <Label>Equipment Available</Label>
        <ChipGroup
          options={EQUIPMENT}
          selected={data.equipment ? [data.equipment] : []}
          onToggle={(v) => update({ equipment: v })}
        />
      </ScrollView>

      <View className="items-center" style={{ paddingBottom: s(SPACE.l), paddingTop: s(SPACE.s) }}>
        {message ? (
          <AppText className="text-small" style={{ marginBottom: s(SPACE.s) }}>
            {message}
          </AppText>
        ) : null}
        <Pressable
          onPress={handleNext}
          className="items-center justify-center bg-mint-dark active:opacity-80"
          style={{ width: s(PRIMARY_BUTTON_WIDTH), height: s(CONTROL_HEIGHT), borderRadius: s(RADIUS.m) }}
        >
          <AppText className="font-nunito-bold text-body text-white">Next &gt;</AppText>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}
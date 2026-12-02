import { ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import AppText from "../../../components/AppText";
import CalendarPlaceholder from "../../../components/CalendarPlaceholder";
import DayList from "../../../components/DayList";
import PillButton from "../../../components/PillButton";
import { usePlan } from "../../../components/PlanContext";
import { useScale } from "../../../components/PhoneFrame";
import { SPACE } from "../../../constants/layout";

export default function Workout() {
  const s = useScale();
  const router = useRouter();
  const { plan } = usePlan();

  return (
    <SafeAreaView edges={["top"]} className="flex-1 bg-ivory">
      <ScrollView contentContainerStyle={{ padding: s(SPACE.m), paddingBottom: s(SPACE.xl) }}>
        <CalendarPlaceholder />

        {plan ? (
          <>
            <AppText
              className="font-nunito-bold text-body text-black"
              style={{ marginTop: s(SPACE.m), marginBottom: s(SPACE.s) }}
            >
              {"Let's Start Working Out!"}
            </AppText>
            <DayList
              days={plan.days}
              onPressDay={(i) =>
                router.push({ pathname: "/workout/plan", params: { index: String(i) } })
              }
            />
          </>
        ) : (
          <View className="items-center" style={{ marginTop: s(SPACE.m), gap: s(SPACE.l) }}>
            <AppText className="font-nunito-bold text-body text-black">
              Ready to Start Working Out?
            </AppText>
            <PillButton
              label="Create Plan"
              tone="greenSoft"
              size="lg"
              width={220}
              onPress={() => router.push("/workout/create-plan")}
            />
            {/* Dummy for now: will open the list of saved plans */}
            <PillButton label="Use Existing Plan" tone="pink" size="lg" width={220} onPress={() => {}} />
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}
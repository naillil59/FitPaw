import { View } from "react-native";
import AppText from "./AppText";
import { useScale } from "./PhoneFrame";
import { BORDER, CARD_WIDTH, SPACE } from "../constants/layout";

export default function LabeledDivider({ label }: { label: string }) {
  const s = useScale();
  return (
    <View
      className="flex-row items-center"
      style={{ width: s(CARD_WIDTH), marginTop: s(SPACE.l), marginBottom: s(SPACE.m) }}
    >
      <View className="flex-1 bg-black" style={{ height: BORDER.thin }} />
      <AppText className="text-small text-black" style={{ marginHorizontal: s(SPACE.m) }}>
        {label}
      </AppText>
      <View className="flex-1 bg-black" style={{ height: BORDER.thin }} />
    </View>
  );
}
import { View } from "react-native";
import AppText from "./AppText";
import { useScale } from "./PhoneFrame";
import { BORDER, CALENDAR_HEIGHT } from "../constants/layout";

export default function CalendarPlaceholder() {
  const s = useScale();
  return (
    <View
      className="items-center justify-center border-stone-dark bg-white"
      style={{ height: s(CALENDAR_HEIGHT), borderWidth: BORDER.thin }}
    >
      <AppText className="font-nunito-bold text-header text-black">Calendar</AppText>
    </View>
  );
}
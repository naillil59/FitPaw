import { View } from "react-native";
import AppText from "./AppText";
import PlanRow from "./PlanRow";
import { useScale } from "./PhoneFrame";
import { SPACE } from "../constants/layout";
import { PlanDay, formatFocus } from "../lib/plan";

type Props = { days?: PlanDay[]; onPressDay?: (index: number) => void };

// Seven rows. Empty and untappable until a plan exists.
export default function DayList({ days, onPressDay }: Props) {
  const s = useScale();

  return (
    <View style={{ gap: s(SPACE.s) }}>
      {Array.from({ length: days?.length ?? 7 }, (_, i) => {
        const day = days?.[i];
        return (
          <View key={i} className="flex-row items-center">
            <AppText className="text-small text-black" style={{ width: s(64) }}>
              Day {i + 1}
            </AppText>
            <View className="flex-1">
              <PlanRow
                label={day ? formatFocus(day.focus) : ""}
                colorIndex={i}
                chevron={!!day}
                onPress={day && onPressDay ? () => onPressDay(i) : undefined}
              />
            </View>
          </View>
        );
      })}
    </View>
  );
}
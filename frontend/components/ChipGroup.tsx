import { Pressable, View } from "react-native";
import AppText from "./AppText";
import { useScale } from "./PhoneFrame";
import { BORDER, CHIP_HEIGHT, RADIUS, SPACE } from "../constants/layout";

export type Option = { label: string; value: string };

type Props = {
  options: Option[];
  selected: string[];
  onToggle: (value: string) => void;
  columns?: number;
};

// For multi-select: add the value if missing, remove it if present
export const toggleValue = (list: string[], v: string) =>
  list.includes(v) ? list.filter((x) => x !== v) : [...list, v];

export default function ChipGroup({ options, selected, onToggle, columns = 3 }: Props) {
  const s = useScale();
  const gap = s(SPACE.s);

  return (
    <View className="flex-row flex-wrap" style={{ marginHorizontal: -gap / 2 }}>
      {options.map((o) => {
        const isSelected = selected.includes(o.value);
        return (
          <View key={o.value} style={{ width: `${100 / columns}%`, padding: gap / 2 }}>
            <Pressable
              onPress={() => onToggle(o.value)}
              accessibilityRole="button"
              accessibilityState={{ selected: isSelected }}
              className={`items-center justify-center active:opacity-80 ${
                isSelected ? "border-mint-dark bg-white" : "border-stone-light bg-white"
              }`}
              style={{
                height: s(CHIP_HEIGHT),
                borderWidth: isSelected ? BORDER.thick : BORDER.thin,
                borderRadius: s(RADIUS.s),
              }}
            >
              <AppText className={isSelected ? "text-small text-mint-dark" : "text-small text-stone-dark"}>
                {o.label}
              </AppText>
            </Pressable>
          </View>
        );
      })}
    </View>
  );
}
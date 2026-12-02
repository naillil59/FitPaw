import { Pressable } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import AppText from "./AppText";
import { useScale } from "./PhoneFrame";
import { ICON, RADIUS, ROW_HEIGHT, SPACE } from "../constants/layout";

// Tailwind needs these as literal strings
const ROW_COLORS = ["bg-mint-light", "bg-blush", "bg-butter"];

type Props = {
  label: string;
  colorIndex: number; // cycles green, pink, yellow
  onPress?: () => void;
  onRemove?: () => void;
  chevron?: boolean;
};

export default function PlanRow({ label, colorIndex, onPress, onRemove, chevron }: Props) {
  const s = useScale();

  return (
    <Pressable
      onPress={onPress}
      disabled={!onPress}
      className={`flex-row items-center justify-between active:opacity-80 ${ROW_COLORS[colorIndex % 3]}`}
      style={{
        minHeight: s(ROW_HEIGHT),
        paddingHorizontal: s(SPACE.m),
        paddingVertical: s(SPACE.xs),
        borderRadius: s(RADIUS.s),
      }}
    >
      <AppText className="flex-1 text-small text-black">{label}</AppText>
      {chevron ? <Ionicons name="chevron-forward" size={s(ICON.s)} color="#000000" /> : null}
      {onRemove ? (
        <Pressable onPress={onRemove} hitSlop={10} accessibilityLabel="Remove">
          <Ionicons name="close" size={s(ICON.m)} color="#000000" />
        </Pressable>
      ) : null}
    </Pressable>
  );
}
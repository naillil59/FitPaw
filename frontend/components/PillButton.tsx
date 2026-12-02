import { Pressable } from "react-native";
import AppText from "./AppText";
import { useScale } from "./PhoneFrame";
import { CONTROL_HEIGHT, RADIUS, SPACE } from "../constants/layout";

const TONES = {
  green: { box: "bg-mint-dark", text: "text-white" },
  greenSoft: { box: "bg-mint-light", text: "text-mint-dark" },
  pink: { box: "bg-blush", text: "text-black" },
  yellow: { box: "bg-butter", text: "text-black" },
};
const SIZES = {
  sm: { height: 32, text: "text-small" },
  md: { height: CONTROL_HEIGHT, text: "text-body" },
  lg: { height: 64, text: "text-body" },
};

type Props = {
  label: string;
  onPress: () => void;
  tone?: keyof typeof TONES;
  size?: keyof typeof SIZES;
  width?: number;
  pill?: boolean;
  disabled?: boolean;
};

export default function PillButton({
  label, onPress, tone = "green", size = "md", width, pill = true, disabled,
}: Props) {
  const s = useScale();
  const t = TONES[tone];
  const z = SIZES[size];

  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      className={`items-center justify-center active:opacity-80 ${t.box}`}
      style={{
        height: s(z.height),
        width: width ? s(width) : undefined,
        paddingHorizontal: width ? 0 : s(SPACE.l),
        borderRadius: pill ? s(z.height / 2) : s(RADIUS.m),
        opacity: disabled ? 0.6 : 1,
      }}
    >
      <AppText className={`font-nunito-bold ${z.text} ${t.text}`}>{label}</AppText>
    </Pressable>
  );
}
import { Image, Pressable } from "react-native";
import AppText from "./AppText";
import { useScale } from "./PhoneFrame";
import { BORDER, CONTROL_HEIGHT, ICON, RADIUS, SOCIAL_BUTTON_WIDTH, SPACE } from "../constants/layout";

type Props = { label: string; icon: number; onPress?: () => void };

export default function SocialButton({ label, icon, onPress }: Props) {
  const s = useScale();
  return (
    <Pressable
      onPress={onPress}
      className="flex-row items-center justify-center border-stone-light bg-white active:opacity-80"
      style={{
        width: s(SOCIAL_BUTTON_WIDTH),
        height: s(CONTROL_HEIGHT),
        borderWidth: BORDER.thin,
        borderRadius: s(RADIUS.s),
        marginBottom: s(SPACE.m),
      }}
    >
      <Image
        source={icon}
        resizeMode="contain"
        style={{ width: s(ICON.m), height: s(ICON.m), marginRight: s(SPACE.s) }}
      />
      <AppText className="text-small text-black">{label}</AppText>
    </Pressable>
  );
}
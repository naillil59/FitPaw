import { Pressable } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useScale } from "./PhoneFrame";
import colors from "../constants/colors";
import { ICON, SPACE } from "../constants/layout";

export default function BackButton() {
  const s = useScale();
  const router = useRouter();
  const insets = useSafeAreaInsets();

  return (
    <Pressable
      onPress={() => (router.canGoBack() ? router.back() : router.replace("/"))}
      hitSlop={12}
      accessibilityLabel="Go back"
      style={{
        position: "absolute",
        top: insets.top + s(SPACE.m), // lower than before; raise or lower SPACE.l to taste
        left: s(SPACE.m),
        padding: s(SPACE.xs),
        zIndex: 10,
        elevation: 10,
      }}
    >
      <Ionicons name="arrow-back" size={s(ICON.m)} color={colors.mint.dark} />
    </Pressable>
  );
}
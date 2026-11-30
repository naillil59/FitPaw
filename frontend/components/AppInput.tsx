import { TextInput, TextInputProps, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { useScale } from "./PhoneFrame";
import colors from "../constants/colors";
import { CONTROL_HEIGHT, ICON, RADIUS, SPACE } from "../constants/layout";

type Props = TextInputProps & { icon?: keyof typeof Ionicons.glyphMap };

export default function AppInput({ icon, style, ...props }: Props) {
  const s = useScale();

  return (
    <View
      className="flex-row items-center bg-stone-light"
      style={{
        height: s(CONTROL_HEIGHT),
        paddingHorizontal: s(SPACE.m),
        borderRadius: s(RADIUS.s),
      }}
    >
      {icon && <Ionicons name={icon} size={s(ICON.s)} color={colors.stone.dark} />}
      <TextInput
        placeholderTextColor={colors.stone.dark}
        className="flex-1 font-nunito text-small"
        style={[{ marginLeft: icon ? s(SPACE.s) : 0 }, style]}
        {...props}
      />
    </View>
  );
}
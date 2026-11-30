import { Text, TextProps } from "react-native";

export default function AppText({ className = "", ...props }: TextProps & { className?: string }) {
  const hasFont = className.includes("font-nunito");
  return <Text className={hasFont ? className : `font-nunito ${className}`} {...props} />;
}
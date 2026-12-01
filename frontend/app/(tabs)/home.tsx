import { View } from "react-native";
import GymScene from "../../components/GymScene";

export default function Home() {
  return (
    <View className="flex-1 overflow-hidden bg-ivory">
      <GymScene mood="normal" />
    </View>
  );
}
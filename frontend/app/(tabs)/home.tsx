import { View } from "react-native";
import GymScene from "../../components/GymScene";
import { usePetMood } from "../../components/PlanContext";

export default function Home() {
  const mood = usePetMood();

  return (
    <View className="flex-1 overflow-hidden bg-ivory">
      <GymScene mood={mood} />
    </View>
  );
}
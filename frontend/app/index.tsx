import { Image, Pressable, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import GymScene from "../components/GymScene";
import { useScale } from "../components/PhoneFrame";
import AppText from "../components/AppText";


export default function Start() {
  const s = useScale();
  const router = useRouter();

  return (
    <View className="flex-1 overflow-hidden">
      <GymScene mood="happy" />

      <SafeAreaView className="flex-1 items-center">
        <Image
          source={require("../assets/images/logo.png")}
          resizeMode="contain"
          style={{ width: s(300), height: s(100), marginTop: s(66) }}
        />

        <Pressable
          onPress={() => router.push("/login")}
          style={{ width: s(240), paddingVertical: s(12), marginTop: s(24) }}
          className="items-center rounded-full bg-mint-dark active:opacity-80"
        >
          <AppText style={{ fontSize: s(20) }} className="text-white">
            Get Started
          </AppText>
        </Pressable>

        <Pressable onPress={() => router.push("/login")} style={{ marginTop: s(8), padding: s(8) }}>
          <AppText style={{ fontSize: s(16) }} className="font-semibold text-mint-dark">
            Sign In
          </AppText>
        </Pressable>
      </SafeAreaView>
    </View>
  );
}
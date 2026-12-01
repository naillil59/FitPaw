import { Image, Pressable, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import GymScene from "../components/GymScene";
import { useScale } from "../components/PhoneFrame";
import AppText from "../components/AppText";
import { LOGO, SPACE } from "../constants/layout";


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
          style={{ width: s(LOGO.width), height: s(LOGO.height), marginTop: s(66) }}
        />

        <Pressable
          onPress={() => router.push("/sign-up")}
          style={{ width: s(240), paddingVertical: s(SPACE.s), marginTop: s(SPACE.l) }}
          className="items-center rounded-full bg-mint-dark active:opacity-80"
        >
          <AppText className="font-nunito-bold text-body text-white">
            Get Started
          </AppText>
        </Pressable>

        <Pressable onPress={() => router.push("/login")} style={{ marginTop: s(SPACE.s), padding: s(SPACE.s) }}>
          <AppText className="text-small font-semibold text-mint-dark">
            Sign In
          </AppText>
        </Pressable>
      </SafeAreaView>
    </View>
  );
}
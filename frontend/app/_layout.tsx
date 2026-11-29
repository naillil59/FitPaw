import "../global.css";
import { Stack } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { useEffect } from "react";
import {
  useFonts,
  Nunito_600SemiBold,
  Nunito_700Bold
} from "@expo-google-fonts/nunito";
import PhoneFrame from "../components/PhoneFrame";

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const [loaded, error] = useFonts({
    Nunito_600SemiBold,
    Nunito_700Bold,
  });

  useEffect(() => {
    if (loaded || error) SplashScreen.hideAsync();
  }, [loaded, error]);

  if (!loaded && !error) return null;

  return (
    <PhoneFrame>
      <Stack screenOptions={{ headerShown: false }} />
    </PhoneFrame>
  );
}
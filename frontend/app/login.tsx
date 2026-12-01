import { useState } from "react";
import { Image, KeyboardAvoidingView, Platform, Pressable, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import AppText from "../components/AppText";
import AppInput from "../components/AppInput";
import { useScale } from "../components/PhoneFrame";
import { BORDER, CARD_WIDTH, CONTROL_HEIGHT, ICON, RADIUS, SPACE, LOGO } from "../constants/layout";
import { supabase } from "../lib/supabase";

const PRIMARY_BUTTON_WIDTH = 230;
const SOCIAL_BUTTON_WIDTH = 300;

export default function Login() {
  const s = useScale();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSignIn = async () => {
    if (!email.trim() || !password) {
      setMessage("Enter your email and password.");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const { error } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password,
      });

      setMessage(error ? error.message : "Signed in successfully.");
    } catch {
      setMessage("Could not reach Supabase. Try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView className="flex-1 bg-ivory">
      <KeyboardAvoidingView
        className="flex-1"
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView
          contentContainerStyle={{
            flexGrow: 1,
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: s(SPACE.xxl), // nudges the block above true center
          }}
          keyboardShouldPersistTaps="handled"
        >
          <Image
            source={require("../assets/images/logo.png")}
            resizeMode="contain"
            style={{ width: s(LOGO.width), height: s(LOGO.height) }}
          />

          {/* Sign-in card */}
          <View
            className="border-mint-dark bg-white"
            style={{
              width: s(CARD_WIDTH),
              marginTop: s(SPACE.l),
              padding: s(SPACE.l),
              borderWidth: BORDER.thick,
              borderRadius: s(RADIUS.l),
            }}
          >
            <AppText
              className="text-center font-nunito-bold text-header text-black"
              style={{ marginBottom: s(SPACE.m) }}
            >
              Sign In
            </AppText>

            <AppInput
              icon="mail-outline"
              placeholder="Enter your email"
              value={email}
              onChangeText={setEmail}
              autoCapitalize="none"
              keyboardType="email-address"
              autoComplete="email"
            />
            <View style={{ height: s(SPACE.m) }} />
            <AppInput
              icon="lock-closed-outline"
              placeholder="Enter your password"
              value={password}
              onChangeText={setPassword}
              secureTextEntry
              autoCapitalize="none"
              autoComplete="password"
            />

            <Pressable onPress={() => { }} style={{ alignSelf: "flex-end", marginTop: s(SPACE.s) }}>
              <AppText className="text-small text-mint-dark">Forgot Password?</AppText>
            </Pressable>

            <Pressable
              onPress={handleSignIn}
              disabled={loading}
              className="items-center justify-center self-center bg-mint-dark active:opacity-80"
              style={{
                width: s(PRIMARY_BUTTON_WIDTH),
                height: s(CONTROL_HEIGHT),
                marginTop: s(SPACE.m),
                borderRadius: s(RADIUS.m),
              }}
            >
              <AppText className="font-nunito-bold text-body text-white">Sign In</AppText>
            </Pressable>
            {message ? <AppText className="mt-2 text-center">{message}</AppText> : null}
          </View>

          {/* Divider with lines on both sides */}
          <View
            className="flex-row items-center"
            style={{ width: s(CARD_WIDTH), marginTop: s(SPACE.l), marginBottom: s(SPACE.m) }}
          >
            <View className="flex-1 bg-black" style={{ height: BORDER.thin }} />
            <AppText className="text-small text-black" style={{ marginHorizontal: s(SPACE.m) }}>
              Sign in with social media
            </AppText>
            <View className="flex-1 bg-black" style={{ height: BORDER.thin }} />
          </View>

          <SocialButton label="Sign in with Google" icon={require("../assets/images/google.png")} />
          <SocialButton label="Sign in with Apple" icon={require("../assets/images/apple.png")} />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

function SocialButton({ label, icon }: { label: string; icon: number }) {
  const s = useScale();
  return (
    <Pressable
      onPress={() => { }}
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
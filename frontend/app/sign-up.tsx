import { useState } from "react";
import { Image, KeyboardAvoidingView, Platform, Pressable, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import AppText from "../components/AppText";
import AppInput from "../components/AppInput";
import BackButton from "../components/BackButton";
import LabeledDivider from "../components/LabeledDivider";
import SocialButton from "../components/SocialButton";
import { useScale } from "../components/PhoneFrame";
import {
  BORDER, CARD_WIDTH, CONTROL_HEIGHT, LOGO, PRIMARY_BUTTON_WIDTH, RADIUS, SPACE,
} from "../constants/layout";
import { supabase } from "../lib/supabase";

export default function SignUp() {
  const s = useScale();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const handleCreate = async () => {
    if (!email.trim() || !password) {
      setMessage("Enter your email and a password.");
      return;
    }
    if (password.length < 6) {
      setMessage("Password must be at least 6 characters.");
      return;
    }
    if (password !== confirm) {
      setMessage("Passwords don't match.");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const { data, error } = await supabase.auth.signUp({
        email: email.trim(),
        password,
      });

      if (error) {
        setMessage(error.message);
      } else if (!data.session) {
        // Email confirmation is turned on in Supabase
        setMessage("Check your email to confirm your account, then sign in.");
      } else {
        router.replace("/user-info");
      }
    } catch {
      setMessage("Could not reach Supabase. Try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <View className="flex-1 bg-ivory">
    <SafeAreaView className="flex-1">
      <KeyboardAvoidingView
        className="flex-1"
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView
          contentContainerStyle={{
            flexGrow: 1,
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: s(SPACE.xxl),
          }}
          keyboardShouldPersistTaps="handled"
        >
          <Image
            source={require("../assets/images/logo.png")}
            resizeMode="contain"
            style={{ width: s(LOGO.width), height: s(LOGO.height) }}
          />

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
              Create an Account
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
              autoComplete="new-password"
            />
            <View style={{ height: s(SPACE.m) }} />
            <AppInput
              icon="lock-closed-outline"
              placeholder="Confirm your password"
              value={confirm}
              onChangeText={setConfirm}
              secureTextEntry
              autoCapitalize="none"
              autoComplete="new-password"
            />

            <Pressable
              onPress={handleCreate}
              disabled={loading}
              className="items-center justify-center self-center bg-mint-dark active:opacity-80"
              style={{
                width: s(PRIMARY_BUTTON_WIDTH),
                height: s(CONTROL_HEIGHT),
                marginTop: s(SPACE.l),
                borderRadius: s(RADIUS.m),
                opacity: loading ? 0.6 : 1,
              }}
            >
              <AppText className="font-nunito-bold text-body text-white">
                {loading ? "Creating..." : "Create"}
              </AppText>
            </Pressable>
            {message ? (
              <AppText className="text-center text-small" style={{ marginTop: s(SPACE.s) }}>
                {message}
              </AppText>
            ) : null}
          </View>

          <LabeledDivider label="Create with social media" />

          <SocialButton label="Sign up with Google" icon={require("../assets/images/google.png")} />
          <SocialButton label="Sign up with Apple" icon={require("../assets/images/apple.png")} />
        </ScrollView>
        </KeyboardAvoidingView>
    </SafeAreaView>
    <BackButton />
  </View>

  );
}
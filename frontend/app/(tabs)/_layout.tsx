import { Tabs } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import colors from "../../constants/colors";


export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarStyle: { backgroundColor: colors.nav, borderTopWidth: 0 },
        tabBarActiveTintColor: colors.mint.dark,
        tabBarInactiveTintColor: "#000000",
        tabBarLabelStyle: { fontFamily: "Nunito_600SemiBold" },
      }}
    >
      <Tabs.Screen
        name="home"
        options={{
          title: "Home",
          tabBarIcon: ({ color, size }) => <Ionicons name="home-outline" size={size} color={color as string} />,
        }}
      />
      <Tabs.Screen
        name="workout"
        options={{
          title: "Workout",
          tabBarIcon: ({ color, size }) => <Ionicons name="barbell-outline" size={size} color={color as string} />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: "Profile",
          tabBarIcon: ({ color, size }) => <Ionicons name="stats-chart-outline" size={size} color={color as string} />,
        }}
      />
      <Tabs.Screen
        name="pet"
        options={{
            title: "Pet",
            tabBarIcon: ({ color, size }) => <Ionicons name="paw-outline" size={size} color={color as string} />,
        }}
      />
    </Tabs>
    
  );
}
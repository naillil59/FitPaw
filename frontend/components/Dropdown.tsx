import { useEffect } from "react";
import { FlatList, Keyboard, Pressable, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppText from "./AppText";
import { useOverlay } from "./OverlayHost";
import { useScale } from "./PhoneFrame";
import colors from "../constants/colors";
import { BORDER, CONTROL_HEIGHT, ICON, RADIUS, SPACE } from "../constants/layout";

export type Item = { label: string; value: string };

export const range = (from: number, to: number): Item[] => {
  const step = from <= to ? 1 : -1;
  const out: Item[] = [];
  for (let n = from; step > 0 ? n <= to : n >= to; n += step) {
    out.push({ label: String(n), value: String(n) });
  }
  return out;
};

type SheetProps = {
  title: string;
  items: Item[];
  value: string;
  onSelect: (v: string) => void;
  onClose: () => void;
};

function DropdownSheet({ title, items, value, onSelect, onClose }: SheetProps) {
  const s = useScale();
  const insets = useSafeAreaInsets();

  return (
    <View style={{ flex: 1, justifyContent: "flex-end" }}>
      {/* Tap outside to close */}
      <Pressable
        onPress={onClose}
        accessibilityLabel="Close"
        style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, backgroundColor: "rgba(0,0,0,0.3)" }}
      />
      <View
        className="bg-white"
        style={{
          maxHeight: "60%",
          borderTopLeftRadius: s(RADIUS.l),
          borderTopRightRadius: s(RADIUS.l),
          overflow: "hidden",
          paddingBottom: insets.bottom,
        }}
      >
        <AppText
          className="text-center font-nunito-bold text-body text-black"
          style={{ paddingVertical: s(SPACE.m) }}
        >
          {title}
        </AppText>
        <FlatList
          data={items}
          keyExtractor={(i) => i.value}
          initialScrollIndex={Math.max(0, items.findIndex((i) => i.value === value))}
          getItemLayout={(_, index) => ({ length: s(CONTROL_HEIGHT), offset: s(CONTROL_HEIGHT) * index, index })}
          renderItem={({ item }) => {
            const isSelected = item.value === value;
            return (
              <Pressable
                onPress={() => onSelect(item.value)}
                className={isSelected ? "bg-mint-light" : "bg-white"}
                style={{ height: s(CONTROL_HEIGHT), justifyContent: "center", paddingHorizontal: s(SPACE.l) }}
              >
                <AppText className={isSelected ? "font-nunito-bold text-body text-mint-dark" : "text-body text-black"}>
                  {item.label}
                </AppText>
              </Pressable>
            );
          }}
        />
      </View>
    </View>
  );
}

type Props = {
  placeholder: string;
  value: string;
  items: Item[];
  onChange: (value: string) => void;
};

export default function Dropdown({ placeholder, value, items, onChange }: Props) {
  const s = useScale();
  const { show, hide } = useOverlay();
  const selected = items.find((i) => i.value === value);

  // Don't leave a sheet open if the screen goes away
  useEffect(() => hide, [hide]);

  const open = () => {
    Keyboard.dismiss();
    show(
      <DropdownSheet
        title={placeholder}
        items={items}
        value={value}
        onClose={hide}
        onSelect={(v) => {
          onChange(v);
          hide();
        }}
      />
    );
  };

  return (
    <Pressable
      onPress={open}
      accessibilityRole="button"
      className="flex-row items-center justify-between border-stone-light bg-white active:opacity-80"
      style={{
        height: s(CONTROL_HEIGHT),
        paddingHorizontal: s(SPACE.m),
        borderWidth: BORDER.thin,
        borderRadius: s(RADIUS.s),
      }}
    >
      <AppText
        className={selected ? "text-small text-black" : "text-small text-stone-dark"}
        numberOfLines={1}
      >
        {selected ? selected.label : placeholder}
      </AppText>
      <Ionicons name="chevron-down" size={s(ICON.s)} color={colors.stone.dark} />
    </Pressable>
  );
}
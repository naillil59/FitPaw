import { Platform, View, useWindowDimensions } from "react-native";
import { ReactNode, createContext, useContext } from "react";
import { OverlayProvider } from "./OverlayHost";

const DESIGN_W = 390; // Figma frame width

// web preview limits (roughly small Android to the largest iPhone)
const MIN_W = 320;
const MAX_W = 430;
const MIN_H = 568;
const MAX_H = 932;

// how far content may scale relative to the 390 design
const MIN_SCALE = 0.85;
const MAX_SCALE = 1.2;

const clamp = (n: number, lo: number, hi: number) => Math.min(Math.max(n, lo), hi);

const ScaleContext = createContext(1);

// s(227) -> 227 scaled for the current frame width
export function useScale() {
  const scale = useContext(ScaleContext);
  return (n: number) => n * scale;
}

export default function PhoneFrame({ children }: { children: ReactNode }) {
  const { width, height } = useWindowDimensions();

  if (Platform.OS !== "web") {
    const scale = clamp(width / DESIGN_W, MIN_SCALE, MAX_SCALE);
    return (
      <ScaleContext.Provider value={scale}>
        <View className="flex-1 bg-ivory">
          <OverlayProvider>{children}</OverlayProvider>
        </View>
      </ScaleContext.Provider>
    );
  }

  const frameW = clamp(width, MIN_W, MAX_W);
  const frameH = clamp(height, MIN_H, MAX_H);
  const scale = clamp(frameW / DESIGN_W, MIN_SCALE, MAX_SCALE);

  return (
    <ScaleContext.Provider value={scale}>
      <View className="flex-1 items-center justify-center overflow-hidden bg-ivory">
        <View
          className="overflow-hidden bg-ivory"
          style={{ width: frameW, height: frameH }}
        >
          <OverlayProvider>{children}</OverlayProvider>
        </View>
      </View>
    </ScaleContext.Provider>
  );
}
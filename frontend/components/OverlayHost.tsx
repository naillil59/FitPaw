import { ReactNode, createContext, useCallback, useContext, useMemo, useState } from "react";
import { StyleSheet, View } from "react-native";

type Ctx = { show: (node: ReactNode) => void; hide: () => void };
const OverlayContext = createContext<Ctx | null>(null);

export function OverlayProvider({ children }: { children: ReactNode }) {
  const [node, setNode] = useState<ReactNode>(null);
  const show = useCallback((n: ReactNode) => setNode(n), []);
  const hide = useCallback(() => setNode(null), []);
  const value = useMemo(() => ({ show, hide }), [show, hide]);

  return (
    <OverlayContext.Provider value={value}>
      {children}
      {node ? (
        <View style={[StyleSheet.absoluteFill, { zIndex: 100, elevation: 100 }]}>{node}</View>
      ) : null}
    </OverlayContext.Provider>
  );
}

export function useOverlay() {
  const ctx = useContext(OverlayContext);
  if (!ctx) throw new Error("useOverlay must be used inside OverlayProvider");
  return ctx;
}
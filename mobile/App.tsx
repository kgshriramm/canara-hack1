import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { ArrowLeftRight, Briefcase, Home, ScanLine, Shield } from "lucide-react-native";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";

import { HomeScreen } from "./screens/HomeScreen";
import { TransactionFlowScreen } from "./screens/TransactionFlowScreen";

type AppView = "home" | "transactions" | "business" | "security";

export default function App() {
  const [view, setView] = useState<AppView>("home");
  const [scannerSignal, setScannerSignal] = useState(0);

  const openScannerTab = () => {
    setView("transactions");
    setScannerSignal((prev) => prev + 1);
  };

  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.safe}>
        <View style={styles.content}>
          {view === "home" && (
            <HomeScreen
              onTransferPress={() => setView("transactions")}
              onAddMoneyPress={() => setView("transactions")}
              onBalancePress={() => setView("transactions")}
              onMorePress={() => setView("business")}
              onBellPress={() => setView("security")}
              navigation={{ navigate: (screen: string) => console.log("navigate", screen) }}
            />
          )}
          {view === "transactions" && <TransactionFlowScreen autoOpenScannerSignal={scannerSignal} />}
          {view === "business" && <PlaceholderScreen title="Business" subtitle="Business insights will appear here." />}
          {view === "security" && <PlaceholderScreen title="Security" subtitle="Fraud alerts and security controls will appear here." />}
        </View>

        <View style={styles.navWrap}>
          <Pressable style={styles.navItem} onPress={() => setView("home")}>
            <Home size={20} color={view === "home" ? "#7CF29A" : "#98A2B3"} />
          </Pressable>

          <Pressable style={styles.navItem} onPress={() => setView("transactions")}>
            <ArrowLeftRight size={20} color={view === "transactions" ? "#7CF29A" : "#98A2B3"} />
          </Pressable>

          <Pressable style={styles.centerBtn} onPress={openScannerTab}>
            <ScanLine size={22} color="#0B0B10" />
          </Pressable>

          <Pressable style={styles.navItem} onPress={() => setView("business")}>
            <Briefcase size={20} color={view === "business" ? "#7CF29A" : "#98A2B3"} />
          </Pressable>

          <Pressable style={styles.navItem} onPress={() => setView("security")}>
            <Shield size={20} color={view === "security" ? "#7CF29A" : "#98A2B3"} />
          </Pressable>
        </View>
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

type PlaceholderScreenProps = {
  title: string;
  subtitle: string;
};

function PlaceholderScreen({ title, subtitle }: PlaceholderScreenProps) {
  return (
    <View style={styles.placeholder}>
      <Text style={styles.placeholderTitle}>{title}</Text>
      <Text style={styles.placeholderSub}>{subtitle}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#0B0B10" },
  content: { flex: 1 },
  navWrap: {
    height: 72,
    marginHorizontal: 14,
    marginBottom: 10,
    borderRadius: 20,
    backgroundColor: "#111827",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
    position: "relative",
  },
  navItem: {
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: "center",
    alignItems: "center",
  },
  centerBtn: {
    width: 58,
    height: 58,
    borderRadius: 29,
    backgroundColor: "#F3BE57",
    justifyContent: "center",
    alignItems: "center",
    marginTop: -24,
    borderWidth: 5,
    borderColor: "#0B0B10",
  },
  placeholder: { flex: 1, justifyContent: "center", alignItems: "center", paddingHorizontal: 24 },
  placeholderTitle: { color: "#F5F7FA", fontSize: 24, fontWeight: "800", marginBottom: 8 },
  placeholderSub: { color: "#9AA4B2", textAlign: "center" },
});


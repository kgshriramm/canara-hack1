import React, { useState } from "react";
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from "react-native";
import {
  Bell,
  ArrowDownToLine,
  LayoutGrid,
  ArrowUpRight,
  ArrowDownLeft,
  ArrowUpFromLine,
} from "lucide-react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { colors } from "../theme/colors";

type HomeScreenProps = {
  navigation?: {
    navigate: (screen: string) => void;
  };
  onTransferPress?: () => void;
  onAddMoneyPress?: () => void;
  onBalancePress?: () => void;
  onMorePress?: () => void;
  onBellPress?: () => void;
};

const FILTERS = ["This Day", "This Week", "This Month", "6 Month"] as const;
type FilterLabel = (typeof FILTERS)[number];

export const HomeScreen = ({
  navigation,
  onTransferPress,
  onAddMoneyPress,
  onBalancePress,
  onMorePress,
  onBellPress,
}: HomeScreenProps) => {
  const insets = useSafeAreaInsets();
  const [activeFilter, setActiveFilter] = useState<FilterLabel>("This Week");

  const navigate = (screen: string) => {
    if (navigation && typeof navigation.navigate === "function") {
      navigation.navigate(screen);
    }
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={{ paddingTop: insets.top + 8, paddingBottom: 130 }}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.header}>
        <TouchableOpacity style={styles.profileSection} onPress={() => navigate("ProfileTab")}>
          <View style={styles.avatarPlaceholder} />
          <View style={styles.greetingContainer}>
            <Text style={styles.nameText}>Pratham P N</Text>
            <Text style={styles.greetingText}>Welcome Back!</Text>
          </View>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.bellBtn}
          onPress={() => (onBellPress ? onBellPress() : console.log("Navigate to notifications"))}
        >
          <Bell color={colors.text} size={20} />
        </TouchableOpacity>
      </View>

      <View style={styles.quickActionsContainer}>
        <View style={styles.actionItem}>
          <TouchableOpacity style={styles.actionBtn} onPress={() => onAddMoneyPress && onAddMoneyPress()}>
            <ArrowDownToLine color={colors.text} size={20} />
          </TouchableOpacity>
          <Text style={styles.actionText}>Add Money</Text>
        </View>

        <View style={styles.actionItem}>
          <TouchableOpacity style={styles.actionBtn} onPress={() => onBalancePress && onBalancePress()}>
            <Text style={{ color: colors.primary, fontWeight: "700", fontSize: 16 }}>₹</Text>
          </TouchableOpacity>
          <Text style={styles.actionText}>Balance</Text>
        </View>

        <View style={styles.actionItem}>
          <TouchableOpacity
            style={styles.actionBtn}
            onPress={() => (onTransferPress ? onTransferPress() : navigate("EnterUpiId"))}
          >
            <ArrowUpFromLine color={colors.text} size={20} />
          </TouchableOpacity>
          <Text style={styles.actionText}>Transfer</Text>
        </View>

        <View style={styles.actionItem}>
          <TouchableOpacity style={styles.actionBtn} onPress={() => onMorePress && onMorePress()}>
            <LayoutGrid color={colors.text} size={20} />
          </TouchableOpacity>
          <Text style={styles.actionText}>More</Text>
        </View>
      </View>

      <View style={styles.activityHeader}>
        <Text style={styles.sectionTitle}>Recent activity</Text>
      </View>

      <View style={styles.filterRow}>
        {FILTERS.map((filter) =>
          filter === activeFilter ? (
            <View key={filter} style={styles.activeFilter}>
              <Text style={styles.activeFilterText}>{filter}</Text>
            </View>
          ) : (
            <TouchableOpacity key={filter} onPress={() => setActiveFilter(filter)}>
              <Text style={styles.inactiveFilter}>{filter}</Text>
            </TouchableOpacity>
          ),
        )}
      </View>

      <View style={styles.transactions}>
        <View style={styles.txItem}>
          <View style={[styles.txIconContainer, { backgroundColor: "#1E1E2A" }]}>
            <ArrowUpRight color="#7b61ff" size={24} />
          </View>
          <View style={styles.txDetails}>
            <Text style={styles.txTitle}>
              To Shriram - <Text style={styles.txCategory}>Work</Text>
            </Text>
            <Text style={styles.txDate}>12 Jun 2022</Text>
          </View>
          <Text style={styles.txAmountNegative}>-₹19</Text>
        </View>

        <View style={styles.txItem}>
          <View style={[styles.txIconContainer, { backgroundColor: "#2A2E1A" }]}>
            <ArrowDownLeft color={colors.primary} size={24} />
          </View>
          <View style={styles.txDetails}>
            <Text style={styles.txTitle}>
              From NEON - <Text style={styles.txCategory}>Salary</Text>
            </Text>
            <Text style={styles.txDate}>10 Jun 2022</Text>
          </View>
          <Text style={styles.txAmountPositive}>+₹859</Text>
        </View>

        <View style={styles.txItem}>
          <View style={[styles.txIconContainer, { backgroundColor: "#1E1E2A" }]}>
            <ArrowUpRight color="#7b61ff" size={24} />
          </View>
          <View style={styles.txDetails}>
            <Text style={styles.txTitle}>
              To Hemanth Kumar - <Text style={styles.txCategory}>Work</Text>
            </Text>
            <Text style={styles.txDate}>7 Jun 2022</Text>
          </View>
          <Text style={styles.txAmountNegative}>₹479</Text>
        </View>

        <View style={styles.txItem}>
          <View style={[styles.txIconContainer, { backgroundColor: "#2A2E1A" }]}>
            <ArrowDownLeft color={colors.primary} size={24} />
          </View>
          <View style={styles.txDetails}>
            <Text style={styles.txTitle}>
              From NEON - <Text style={styles.txCategory}>Bonus</Text>
            </Text>
            <Text style={styles.txDate}>10 Jun 2022</Text>
          </View>
          <Text style={styles.txAmountPositive}>+₹859</Text>
        </View>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 20,
    marginTop: 4,
  },
  profileSection: {
    flexDirection: "row",
    alignItems: "center",
  },
  avatarPlaceholder: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: "#333",
    marginRight: 12,
  },
  greetingContainer: {
    justifyContent: "center",
  },
  nameText: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "700",
    marginBottom: 2,
  },
  greetingText: {
    color: colors.textSecondary,
    fontSize: 12,
  },
  bellBtn: {
    width: 44,
    height: 44,
    borderRadius: 22,
    borderWidth: 1,
    borderColor: "#333",
    justifyContent: "center",
    alignItems: "center",
  },
  quickActionsContainer: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingHorizontal: 20,
    marginTop: 30,
  },
  actionItem: {
    alignItems: "center",
    width: "23%",
  },
  actionBtn: {
    width: 60,
    height: 60,
    borderRadius: 30,
    backgroundColor: colors.surface,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 12,
  },
  actionText: {
    color: colors.textSecondary,
    fontSize: 12,
    fontWeight: "500",
    textAlign: "center",
  },
  activityHeader: {
    paddingHorizontal: 20,
    marginTop: 40,
    marginBottom: 16,
  },
  sectionTitle: {
    color: colors.text,
    fontSize: 18,
    fontWeight: "700",
  },
  filterRow: {
    flexDirection: "row",
    paddingHorizontal: 20,
    marginBottom: 24,
    justifyContent: "space-between",
  },
  activeFilter: {
    backgroundColor: colors.primary,
    paddingHorizontal: 16,
    paddingVertical: 6,
    borderRadius: 16,
  },
  activeFilterText: {
    color: "#000",
    fontWeight: "600",
    fontSize: 12,
  },
  inactiveFilter: {
    color: colors.textSecondary,
    fontSize: 12,
    alignSelf: "center",
  },
  transactions: {
    paddingHorizontal: 20,
  },
  txItem: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 24,
  },
  txIconContainer: {
    width: 50,
    height: 50,
    borderRadius: 16,
    justifyContent: "center",
    alignItems: "center",
    marginRight: 16,
  },
  txDetails: {
    flex: 1,
  },
  txTitle: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "600",
    marginBottom: 4,
  },
  txCategory: {
    color: colors.textSecondary,
    fontWeight: "400",
  },
  txDate: {
    color: colors.textSecondary,
    fontSize: 12,
  },
  txAmountNegative: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "700",
  },
  txAmountPositive: {
    color: colors.text,
    fontSize: 16,
    fontWeight: "700",
  },
});

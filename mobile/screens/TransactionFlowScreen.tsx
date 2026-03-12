import { useEffect, useMemo, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from "react-native";
import Constants from "expo-constants";
import { CameraView, useCameraPermissions } from "expo-camera";
import { SafeAreaView } from "react-native-safe-area-context";

type PayeeType = "merchant" | "personal" | "unknown";
type RiskAction = "allow" | "step_up" | "hold" | "block";
type EntryMode = "scan" | "manual";
type TransactionState =
  | "initiated"
  | "scanned"
  | "parsed"
  | "risk_checked"
  | "allowed"
  | "step_up_required"
  | "on_hold"
  | "blocked"
  | "settled"
  | "failed";

type ScanResponse = {
  is_valid: boolean;
  payee: {
    upi_id: string;
    name: string | null;
    payee_type: PayeeType;
    is_merchant: boolean;
    merchant_code: string | null;
  } | null;
  amount: number | null;
  note: string | null;
  source_url: string | null;
  warnings: string[];
};

type TransactionDecision = {
  risk_score: number;
  risk_status: string;
  action: RiskAction;
  reasons: string[];
  recommended_action: string;
};

type TransactionRiskFeatures = {
  new_payee: boolean;
  high_amount_vs_user_baseline: boolean;
  unusual_time: boolean;
  suspicious_note: boolean;
  call_active: boolean;
  untrusted_source_link: boolean;
  rapid_retries: boolean;
  payee_type: PayeeType;
};

type CreateTransactionResponse = {
  transaction_id: string;
  state: TransactionState;
  decision: TransactionDecision;
  risk_features: TransactionRiskFeatures;
  payee_type: PayeeType;
  is_merchant: boolean;
  requires_step_up: boolean;
};

type TransactionStatusResponse = {
  transaction_id: string;
  user_id: string;
  state: TransactionState;
  amount: number;
  payer_upi_id: string;
  payee_upi_id: string;
  payee_type: PayeeType;
  is_merchant: boolean;
  decision: TransactionDecision;
  risk_features: TransactionRiskFeatures;
  updated_at: string;
};

const detectedHost = (Constants.expoConfig?.hostUri || Constants.expoGoConfig?.debuggerHost || "").split(":")[0];
const DEFAULT_API_BASE = detectedHost ? `http://${detectedHost}:8000` : "http://10.0.2.2:8000";

const makeIdempotencyKey = () => `demo-${Date.now()}`;

type TransactionFlowScreenProps = {
  autoOpenScannerSignal?: number;
};

export function TransactionFlowScreen({ autoOpenScannerSignal = 0 }: TransactionFlowScreenProps) {
  const [entryMode, setEntryMode] = useState<EntryMode>("scan");

  const [userId, setUserId] = useState("manual-user-1");
  const [apiBase, setApiBase] = useState(DEFAULT_API_BASE);
  const [payerUpiId, setPayerUpiId] = useState("alice@oksbi");
  const [sourceUrl, setSourceUrl] = useState("https://upi.mybank.com/pay");
  const [callActive, setCallActive] = useState(false);
  const [idempotencyKey, setIdempotencyKey] = useState(makeIdempotencyKey());

  const [scanPayload, setScanPayload] = useState(
    "upi://pay?pa=shop@oksbi&pn=Fresh%20Store&am=1200&tn=grocery&mc=5411",
  );
  const [manualPayeeUpiId, setManualPayeeUpiId] = useState("friend@oksbi");
  const [manualAmount, setManualAmount] = useState("1500");
  const [manualNote, setManualNote] = useState("lunch");
  const [manualPayeeName, setManualPayeeName] = useState("Rahul");
  const [manualMerchantCode, setManualMerchantCode] = useState("");

  const [scanResult, setScanResult] = useState<ScanResponse | null>(null);
  const [createResult, setCreateResult] = useState<CreateTransactionResponse | null>(null);
  const [statusResult, setStatusResult] = useState<TransactionStatusResponse | null>(null);

  const [permission, requestPermission] = useCameraPermissions();
  const [scannerOpen, setScannerOpen] = useState(false);
  const [scannerLocked, setScannerLocked] = useState(false);
  const [lastScannedValue, setLastScannedValue] = useState("");

  const [loading, setLoading] = useState(false);
  const [loadingLabel, setLoadingLabel] = useState("");
  const [error, setError] = useState<string | null>(null);

  const effective = statusResult ?? createResult;

  const riskColor = useMemo(() => {
    if (!effective) return "#6b7280";
    if (effective.decision.risk_score <= 30) return "#0a7d35";
    if (effective.decision.risk_score <= 60) return "#b06b00";
    if (effective.decision.risk_score <= 80) return "#c13b00";
    return "#a10000";
  }, [effective]);

  const runRequest = async <T,>(label: string, fn: () => Promise<T>) => {
    setLoading(true);
    setLoadingLabel(label);
    setError(null);

    try {
      return await fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Request failed";
      setError(msg);
      return null;
    } finally {
      setLoading(false);
      setLoadingLabel("");
    }
  };

  const openScanner = async () => {
    if (!permission?.granted) {
      const next = await requestPermission();
      if (!next.granted) {
        setError("Camera permission is required to scan QR codes.");
        return;
      }
    }

    setEntryMode("scan");
    setError(null);
    setScannerLocked(false);
    setScannerOpen(true);
  };

  useEffect(() => {
    if (autoOpenScannerSignal > 0) {
      void openScanner();
    }
  }, [autoOpenScannerSignal]);

  const onBarcodeScanned = ({ data }: { data: string }) => {
    if (scannerLocked) return;

    const normalized = (data || "").trim();
    if (!normalized) {
      setError("Scanned QR did not contain usable text.");
      return;
    }

    setScannerLocked(true);
    setScanPayload(normalized);
    setLastScannedValue(normalized);
    setScannerOpen(false);

    setTimeout(() => {
      setScannerLocked(false);
    }, 400);
  };

  const scanUpi = async () => {
    const data = await runRequest("Parsing scanned payload...", async () => {
      const res = await fetch(`${apiBase}/api/v1/transactions/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scan_payload: scanPayload,
          source_url: sourceUrl,
        }),
      });

      if (!res.ok) {
        const body = await res.text();
        throw new Error(`Scan failed (${res.status}): ${body}`);
      }
      return (await res.json()) as ScanResponse;
    });

    if (data) {
      setScanResult(data);
      setCreateResult(null);
      setStatusResult(null);
    }
  };

  const createTransaction = async () => {
    const payload: Record<string, unknown> = {
      user_id: userId,
      payer_upi_id: payerUpiId,
      source_url: sourceUrl,
      call_active: callActive,
      idempotency_key: idempotencyKey,
    };

    if (entryMode === "scan") {
      payload.scan_payload = scanPayload;
    } else {
      payload.payee_upi_id = manualPayeeUpiId;
      payload.amount = Number(manualAmount);
      payload.note = manualNote;
      payload.payee_name = manualPayeeName;
      if (manualMerchantCode.trim()) {
        payload.merchant_code = manualMerchantCode.trim();
      }
    }

    const data = await runRequest("Creating transaction...", async () => {
      const res = await fetch(`${apiBase}/api/v1/transactions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const body = await res.text();
        throw new Error(`Create failed (${res.status}): ${body}`);
      }
      return (await res.json()) as CreateTransactionResponse;
    });

    if (data) {
      setCreateResult(data);
      setStatusResult(null);
    }
  };

  const confirmTransaction = async () => {
    if (!createResult) return;

    const data = await runRequest("Confirming transaction...", async () => {
      const res = await fetch(`${apiBase}/api/v1/transactions/${createResult.transaction_id}/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: userId }),
      });

      if (!res.ok) {
        const body = await res.text();
        throw new Error(`Confirm failed (${res.status}): ${body}`);
      }
      return (await res.json()) as TransactionStatusResponse;
    });

    if (data) {
      setStatusResult(data);
    }
  };

  const refreshStatus = async () => {
    if (!createResult) return;

    const data = await runRequest("Refreshing status...", async () => {
      const res = await fetch(`${apiBase}/api/v1/transactions/${createResult.transaction_id}`);
      if (!res.ok) {
        const body = await res.text();
        throw new Error(`Status fetch failed (${res.status}): ${body}`);
      }
      return (await res.json()) as TransactionStatusResponse;
    });

    if (data) {
      setStatusResult(data);
    }
  };

  const resetForm = () => {
    setIdempotencyKey(makeIdempotencyKey());
    setScanResult(null);
    setCreateResult(null);
    setStatusResult(null);
    setError(null);
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Transaction Test Console</Text>
        <Text style={styles.subtitle}>
          Enter details, create transaction, then verify same `transaction_id` in Supabase tables.
        </Text>

        <View style={styles.card}>
          <View style={styles.modeRow}>
            <ModePill active={entryMode === "scan"} label="Scan Payload" onPress={() => setEntryMode("scan")} />
            <ModePill active={entryMode === "manual"} label="Manual Entry" onPress={() => setEntryMode("manual")} />
          </View>

          <Field label="API Base URL" value={apiBase} onChangeText={setApiBase} />
          <Field label="User ID" value={userId} onChangeText={setUserId} />
          <Field label="Payer UPI ID" value={payerUpiId} onChangeText={setPayerUpiId} />
          <Field label="Source URL" value={sourceUrl} onChangeText={setSourceUrl} />
          <Field label="Idempotency Key" value={idempotencyKey} onChangeText={setIdempotencyKey} />

          {entryMode === "scan" ? (
            <>
              <Field label="UPI Scan Payload" value={scanPayload} onChangeText={setScanPayload} multiline />
              <View style={styles.buttonRow}>
                <ActionButton label="Open QR Scanner" onPress={openScanner} disabled={loading} />
                <ActionButton label="Parse Scan" onPress={scanUpi} disabled={loading} />
              </View>
            </>
          ) : (
            <>
              <Field label="Payee UPI ID" value={manualPayeeUpiId} onChangeText={setManualPayeeUpiId} />
              <Field label="Amount" value={manualAmount} onChangeText={setManualAmount} keyboardType="numeric" />
              <Field label="Note" value={manualNote} onChangeText={setManualNote} />
              <Field label="Payee Name (Optional)" value={manualPayeeName} onChangeText={setManualPayeeName} />
              <Field
                label="Merchant Code (Optional)"
                value={manualMerchantCode}
                onChangeText={setManualMerchantCode}
              />
            </>
          )}

          <Toggle label="Call Active (Scam Signal)" value={callActive} onValueChange={setCallActive} />

          <View style={styles.buttonRow}>
            <ActionButton label="Create Transaction" onPress={createTransaction} disabled={loading} />
            <ActionButton label="Reset" onPress={resetForm} disabled={loading} />
          </View>

          <View style={styles.buttonRow}>
            <ActionButton
              label="Confirm"
              onPress={confirmTransaction}
              disabled={
                loading ||
                !createResult ||
                !["allowed", "step_up_required"].includes(createResult.state)
              }
            />
            <ActionButton label="Refresh" onPress={refreshStatus} disabled={loading || !createResult} />
          </View>

          {loading && (
            <View style={styles.loaderWrap}>
              <ActivityIndicator size="small" color="#111827" />
              <Text style={styles.loaderText}>{loadingLabel}</Text>
            </View>
          )}

          {error && <Text style={styles.error}>Error: {error}</Text>}

          {!!lastScannedValue && (
            <Text style={styles.resultLine}>Last scanned payload: {lastScannedValue}</Text>
          )}

          {scanResult && (
            <View style={styles.resultBox}>
              <Text style={styles.sectionTitle}>Parsed Scan</Text>
              <Text style={styles.resultLine}>Valid: {scanResult.is_valid ? "Yes" : "No"}</Text>
              <Text style={styles.resultLine}>Payee: {scanResult.payee?.upi_id ?? "-"}</Text>
              <Text style={styles.resultLine}>Payee Type: {scanResult.payee?.payee_type ?? "-"}</Text>
              <Text style={styles.resultLine}>Amount: {scanResult.amount ?? "-"}</Text>
              {scanResult.warnings.map((w) => (
                <Text key={w} style={styles.warningLine}>
                  - {w}
                </Text>
              ))}
            </View>
          )}

          {effective && (
            <View style={styles.resultBox}>
              <Text style={styles.sectionTitle}>Backend Response</Text>
              <Text style={styles.resultLine}>Transaction ID: {effective.transaction_id}</Text>
              <Text style={styles.resultLine}>State: {effective.state}</Text>
              <Text style={[styles.riskScore, { color: riskColor }]}>Risk Score: {effective.decision.risk_score}</Text>
              <Text style={styles.resultLine}>Action: {effective.decision.action}</Text>
              <Text style={styles.resultLine}>Risk Status: {effective.decision.risk_status}</Text>
              <Text style={styles.resultLine}>Payee Type: {effective.payee_type}</Text>

              <Text style={styles.subheading}>Reasons</Text>
              {effective.decision.reasons.map((reason) => (
                <Text key={reason} style={styles.reasonLine}>
                  - {reason}
                </Text>
              ))}
            </View>
          )}
        </View>
      </ScrollView>

      {scannerOpen && (
        <View style={styles.scannerOverlay}>
          <CameraView
            style={styles.scannerCamera}
            barcodeScannerSettings={{ barcodeTypes: ["qr"] }}
            onBarcodeScanned={scannerLocked ? undefined : onBarcodeScanned}
          />
          <View style={styles.scannerHud}>
            <Text style={styles.scannerText}>Align QR code inside the frame</Text>
            <Pressable style={styles.closeScannerButton} onPress={() => setScannerOpen(false)}>
              <Text style={styles.closeScannerText}>Close Scanner</Text>
            </Pressable>
          </View>
        </View>
      )}
    </SafeAreaView>
  );
}

type FieldProps = {
  label: string;
  value: string;
  onChangeText: (next: string) => void;
  multiline?: boolean;
  keyboardType?: "default" | "numeric";
};

function Field({ label, value, onChangeText, multiline = false, keyboardType = "default" }: FieldProps) {
  return (
    <View style={styles.fieldWrap}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        style={[styles.input, multiline ? styles.inputMultiline : null]}
        value={value}
        onChangeText={onChangeText}
        placeholder={label}
        multiline={multiline}
        keyboardType={keyboardType}
      />
    </View>
  );
}

type ToggleProps = {
  label: string;
  value: boolean;
  onValueChange: (next: boolean) => void;
};

function Toggle({ label, value, onValueChange }: ToggleProps) {
  return (
    <View style={styles.toggleRow}>
      <Text style={styles.label}>{label}</Text>
      <Switch value={value} onValueChange={onValueChange} />
    </View>
  );
}

type ButtonProps = {
  label: string;
  onPress: () => void;
  disabled: boolean;
};

function ActionButton({ label, onPress, disabled }: ButtonProps) {
  return (
    <Pressable style={[styles.button, disabled ? styles.buttonDisabled : null]} onPress={onPress} disabled={disabled}>
      <Text style={styles.buttonText}>{label}</Text>
    </Pressable>
  );
}

type ModePillProps = {
  label: string;
  active: boolean;
  onPress: () => void;
};

function ModePill({ label, active, onPress }: ModePillProps) {
  return (
    <Pressable style={[styles.modePill, active ? styles.modePillActive : null]} onPress={onPress}>
      <Text style={[styles.modePillText, active ? styles.modePillTextActive : null]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#f3f6fa" },
  container: { padding: 16, paddingBottom: 40 },
  title: { fontSize: 25, fontWeight: "800", color: "#0f172a" },
  subtitle: { marginTop: 4, marginBottom: 14, color: "#334155" },
  card: {
    backgroundColor: "#ffffff",
    borderRadius: 14,
    padding: 14,
    shadowColor: "#000",
    shadowOpacity: 0.08,
    shadowOffset: { width: 0, height: 4 },
    shadowRadius: 8,
    elevation: 3,
  },
  modeRow: { flexDirection: "row", gap: 8, marginBottom: 12 },
  modePill: {
    flex: 1,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: "#cbd5e1",
    paddingVertical: 8,
    alignItems: "center",
    backgroundColor: "#f8fafc",
  },
  modePillActive: { backgroundColor: "#111827", borderColor: "#111827" },
  modePillText: { color: "#334155", fontWeight: "700", fontSize: 12 },
  modePillTextActive: { color: "#fff" },
  fieldWrap: { marginBottom: 10 },
  label: { fontSize: 13, color: "#0f172a", marginBottom: 6, fontWeight: "700" },
  input: {
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    backgroundColor: "#fff",
  },
  inputMultiline: { minHeight: 72, textAlignVertical: "top" },
  toggleRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginVertical: 8,
  },
  buttonRow: { flexDirection: "row", gap: 8, marginTop: 8 },
  button: {
    flex: 1,
    backgroundColor: "#111827",
    paddingVertical: 11,
    borderRadius: 10,
    alignItems: "center",
  },
  buttonDisabled: { backgroundColor: "#94a3b8" },
  buttonText: { color: "#fff", fontWeight: "700", fontSize: 13 },
  loaderWrap: { marginTop: 12, flexDirection: "row", alignItems: "center", gap: 8 },
  loaderText: { color: "#334155" },
  error: { marginTop: 12, color: "#9f1239", fontWeight: "600" },
  resultBox: {
    marginTop: 14,
    borderWidth: 1,
    borderColor: "#e2e8f0",
    borderRadius: 12,
    padding: 12,
    backgroundColor: "#f8fafc",
  },
  sectionTitle: { fontWeight: "800", color: "#0f172a", marginBottom: 4 },
  resultLine: { color: "#1e293b", lineHeight: 20 },
  warningLine: { color: "#92400e", lineHeight: 20 },
  riskScore: { fontWeight: "800", fontSize: 18, marginTop: 6 },
  subheading: { marginTop: 10, marginBottom: 3, fontWeight: "700", color: "#0f172a" },
  reasonLine: { color: "#334155", lineHeight: 20 },
  scannerOverlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: "#000",
    zIndex: 100,
  },
  scannerCamera: { flex: 1 },
  scannerHud: {
    position: "absolute",
    bottom: 0,
    width: "100%",
    backgroundColor: "rgba(0,0,0,0.6)",
    padding: 16,
    alignItems: "center",
  },
  scannerText: { color: "#fff", fontWeight: "700", marginBottom: 10 },
  closeScannerButton: {
    backgroundColor: "#fff",
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
  },
  closeScannerText: { color: "#111827", fontWeight: "700" },
});



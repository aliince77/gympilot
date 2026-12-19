import React, { useState } from "react";
import {
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";

const API_URL = "http://localhost:8000/api/v1";

export default function App() {
  const [username, setUsername] = useState("member_demo");
  const [password, setPassword] = useState("demo1234");
  const [token, setToken] = useState<string | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [memberId, setMemberId] = useState<string | null>(null);
  const [netBalance, setNetBalance] = useState<string | null>(null);
  const [payAmount, setPayAmount] = useState("250");
  const [qrToken, setQrToken] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string>("");

  const fetchMyLedger = async (accessToken: string, tId: string) => {
    const lRes = await fetch(`${API_URL}/billing/my-ledger/`, {
      headers: { Authorization: `Bearer ${accessToken}`, "X-Tenant-ID": tId },
    });
    if (lRes.ok) {
      const lData = await lRes.json();
      setMemberId(lData.member_id);
      setNetBalance(lData.net_balance);
    }
  };

  const handleLogin = async () => {
    try {
      const res = await fetch(`${API_URL}/auth/login/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "Giriş başarısız");
      setToken(data.access);

      const meRes = await fetch(`${API_URL}/auth/me/`, {
        headers: { Authorization: `Bearer ${data.access}` },
      });
      const me = await meRes.json();
      if (me.tenants?.length > 0) {
        const tId = me.tenants[0].tenant_id;
        setTenantId(tId);
        setStatusMsg(`Hoş geldiniz: ${me.tenants[0].tenant_name}`);
        await fetchMyLedger(data.access, tId);
      }
    } catch (e: unknown) {
      setStatusMsg(e instanceof Error ? e.message : "Hata oluştu");
    }
  };

  const handleGenerateQr = async () => {
    if (!token || !tenantId) return;
    try {
      const res = await fetch(`${API_URL}/attendance/qr-token/`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "X-Tenant-ID": tenantId,
        },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "QR üretilemedi");
      setQrToken(data.qr_token);
    } catch (e: unknown) {
      setStatusMsg(e instanceof Error ? e.message : "QR hatası");
    }
  };

  const handleMobilePay = async () => {
    if (!token || !tenantId || !memberId || !payAmount) return;
    try {
      const res = await fetch(`${API_URL}/billing/payments/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          "X-Tenant-ID": tenantId,
          "Idempotency-Key": `${Date.now()}-${Math.random()}`,
        },
        body: JSON.stringify({ member_id: memberId, amount: payAmount, method: "online" }),
      });
      if (!res.ok) throw new Error("Ödeme başarısız");
      setStatusMsg("Online ödeme onaylandı!");
      await fetchMyLedger(token, tenantId);
    } catch (e: unknown) {
      setStatusMsg(e instanceof Error ? e.message : "Ödeme hatası");
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.brand}>
          Gym<Text style={styles.brandAccent}>Pilot</Text>
        </Text>
        <Text style={styles.subtitle}>Mobil Üye Uygulaması (Expo)</Text>

        {!token ? (
          <View style={styles.card}>
            <Text style={styles.cardTitle}>Üye Girişi</Text>
            <TextInput
              style={styles.input}
              value={username}
              onChangeText={setUsername}
              placeholder="Kullanıcı adı"
              placeholderTextColor="#64748B"
            />
            <TextInput
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              secureTextEntry
              placeholder="Parola"
              placeholderTextColor="#64748B"
            />
            <TouchableOpacity style={styles.button} onPress={handleLogin}>
              <Text style={styles.buttonText}>Giriş Yap</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <View style={styles.card}>
            <Text style={styles.cardTitle}>Dijital Giriş Kartı (45 sn)</Text>
            <TouchableOpacity style={styles.button} onPress={handleGenerateQr}>
              <Text style={styles.buttonText}>Tek Kullanımlık QR Üret</Text>
            </TouchableOpacity>
            {qrToken && <Text style={styles.qrBox}>{qrToken}</Text>}

            <Text style={[styles.cardTitle, { marginTop: 20 }]}>
              Kalan Borç: {netBalance ?? "—"} TL
            </Text>
            <TextInput
              style={styles.input}
              value={payAmount}
              onChangeText={setPayAmount}
              keyboardType="numeric"
              placeholder="Ödenecek tutar (TL)"
              placeholderTextColor="#64748B"
            />
            <TouchableOpacity style={styles.button} onPress={handleMobilePay}>
              <Text style={styles.buttonText}>Uygulama İçi Online Öde</Text>
            </TouchableOpacity>
          </View>
        )}

        {statusMsg ? <Text style={styles.status}>{statusMsg}</Text> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#060913" },
  scroll: { padding: 24 },
  brand: { fontSize: 28, fontWeight: "800", color: "#F8FAFC" },
  brandAccent: { color: "#10B981" },
  subtitle: { color: "#94A3B8", marginTop: 4, marginBottom: 24 },
  card: {
    backgroundColor: "#0D1322",
    borderRadius: 16,
    padding: 18,
    borderWidth: 1,
    borderColor: "#1E293B",
  },
  cardTitle: { color: "#F8FAFC", fontSize: 16, fontWeight: "700", marginBottom: 12 },
  input: {
    backgroundColor: "#060913",
    color: "#F8FAFC",
    borderWidth: 1,
    borderColor: "#1E293B",
    borderRadius: 10,
    padding: 12,
    marginBottom: 10,
  },
  button: {
    backgroundColor: "#10B981",
    borderRadius: 10,
    padding: 13,
    alignItems: "center",
    marginTop: 4,
  },
  buttonText: { color: "#060913", fontWeight: "700", fontSize: 14 },
  qrBox: {
    marginTop: 14,
    padding: 12,
    borderRadius: 10,
    backgroundColor: "#060913",
    color: "#34D399",
    fontFamily: "monospace",
    textAlign: "center",
  },
  status: { color: "#34D399", marginTop: 16, fontSize: 13 },
});

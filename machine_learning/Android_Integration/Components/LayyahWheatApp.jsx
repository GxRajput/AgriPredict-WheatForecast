import React, { useEffect, useState, useCallback } from 'react';
import { View, Text, TouchableOpacity, ActivityIndicator, ScrollView, StyleSheet } from 'react-native';
import { DEFAULT_BASE_URL, getLatestPrice, getForecast, getExplanation } from '../Services/apiClient';
import { formatPrice, formatSignedChange, trendLabel, trendLabelUrdu } from '../JavaScript/format';
import ForecastList from './ForecastList';

/**
 * Minimal AgriPredict demonstration screen: Layyah Mandi wheat only.
 * Shows latest verified price, 7-day and 30-day forecasts, trend, uncertainty,
 * English and Urdu explanations, warnings, offline status and retry.
 */
export default function LayyahWheatApp({ baseUrl = DEFAULT_BASE_URL }) {
  const [latest, setLatest] = useState(null);
  const [horizon, setHorizon] = useState(7);
  const [forecast, setForecast] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [offline, setOffline] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async (selectedHorizon) => {
    setLoading(true);
    setError('');
    setOffline(false);
    try {
      const [latestRes, forecastRes] = await Promise.all([
        getLatestPrice(baseUrl),
        getForecast(selectedHorizon, baseUrl).catch((e) => ({ status: e.code || 'ERROR', message: e.message })),
      ]);
      setLatest(latestRes);
      setForecast(forecastRes);
      getExplanation(baseUrl).then(setExplanation).catch(() => setExplanation(null));
    } catch (e) {
      setOffline(true);
      setError(e.message || 'Service not reachable');
    } finally {
      setLoading(false);
    }
  }, [baseUrl]);

  useEffect(() => { load(horizon); }, [horizon, load]);

  const onSelectHorizon = (h) => {
    if (h !== horizon) { setForecast(null); setHorizon(h); } else { load(h); }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: 30 }}>
      <Text style={styles.title}>AgriPredict Wheat Forecast</Text>
      <Text style={styles.subtitle}>Layyah Mandi · Wheat · PKR per 40 kg</Text>

      {loading && <ActivityIndicator style={{ marginVertical: 12 }} />}
      {offline && (
        <View style={styles.warningBox}>
          <Text style={styles.warningTitle}>Service offline or unreachable</Text>
          <Text style={styles.warningText}>{error}</Text>
          <Text style={styles.warningText}>Check that the Python prediction service is running and the base URL is correct.</Text>
          <TouchableOpacity style={styles.retryButton} onPress={() => load(horizon)}>
            <Text style={styles.retryText}>Retry</Text>
          </TouchableOpacity>
        </View>
      )}

      {latest && (
        <View style={styles.card}>
          <Text style={styles.cardLabel}>Latest verified wholesale price (FQP)</Text>
          <Text style={styles.bigPrice}>{formatPrice(latest.price_40kg)}</Text>
          <Text style={styles.meta}>Date: {latest.date}</Text>
          {latest.stale && <Text style={styles.stale}>No new official quote since this date. {latest.message}</Text>}
        </View>
      )}

      <View style={styles.tabRow}>
        {[7, 30].map((h) => (
          <TouchableOpacity key={h} onPress={() => onSelectHorizon(h)} style={[styles.tab, horizon === h && styles.tabActive]}>
            <Text style={[styles.tabText, horizon === h && styles.tabTextActive]}>{h}-Day Forecast</Text>
          </TouchableOpacity>
        ))}
      </View>

      {forecast && forecast.status && forecast.status.startsWith('OK') && (
        <View style={styles.card}>
          <Text style={styles.cardLabel}>Trend: {trendLabel(forecast.trend)} · {trendLabelUrdu(forecast.trend)}</Text>
          <Text style={styles.meta}>
            Expected change by day {forecast.horizon_days}: {formatSignedChange(forecast.summary.expected_change_pct)}
          </Text>
          <Text style={styles.meta}>
            Range: {formatPrice(forecast.summary.min_predicted_price)} – {formatPrice(forecast.summary.max_predicted_price)}
          </Text>
          <Text style={styles.meta}>Model: {forecast.model_used} ({forecast.model_version})</Text>
          {(forecast.warnings || []).map((w) => (
            <View key={w.code} style={styles.warningBox}>
              <Text style={styles.warningTitle}>{w.code}</Text>
              <Text style={styles.warningText}>{w.message}</Text>
            </View>
          ))}
          <ForecastList forecast={forecast} />
          <Text style={styles.uncertainty}>{forecast.uncertainty?.note}</Text>
        </View>
      )}

      {forecast && forecast.status && !forecast.status.startsWith('OK') && (
        <View style={styles.card}>
          <Text style={styles.warningTitle}>{forecast.status}</Text>
          <Text style={styles.warningText}>{forecast.message}</Text>
        </View>
      )}

      {explanation && explanation.text && (
        <View style={styles.card}>
          <Text style={styles.cardLabel}>Why? (English)</Text>
          <Text style={styles.body}>{explanation.text.en}</Text>
          <Text style={styles.cardLabel}>وجہ (اردو)</Text>
          <Text style={styles.bodyUrdu}>{explanation.text.ur}</Text>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16, backgroundColor: '#f8fafc' },
  title: { fontSize: 22, fontWeight: '800', color: '#14532d', marginTop: 16 },
  subtitle: { fontSize: 13, color: '#4b5563', marginBottom: 12 },
  card: { backgroundColor: '#ffffff', borderRadius: 12, padding: 14, marginTop: 12, elevation: 1 },
  cardLabel: { fontSize: 13, fontWeight: '700', color: '#374151', marginBottom: 4, marginTop: 6 },
  bigPrice: { fontSize: 28, fontWeight: '800', color: '#14532d' },
  meta: { fontSize: 13, color: '#4b5563', marginTop: 4 },
  stale: { fontSize: 12, color: '#92400e', marginTop: 6 },
  tabRow: { flexDirection: 'row', marginTop: 14 },
  tab: { flex: 1, padding: 10, alignItems: 'center', backgroundColor: '#e5e7eb', borderRadius: 8, marginHorizontal: 4 },
  tabActive: { backgroundColor: '#14532d' },
  tabText: { color: '#374151', fontWeight: '600' },
  tabTextActive: { color: '#ffffff' },
  warningBox: { backgroundColor: '#fef3c7', borderRadius: 8, padding: 10, marginTop: 8 },
  warningTitle: { fontWeight: '700', color: '#92400e' },
  warningText: { color: '#78350f', fontSize: 12, marginTop: 2 },
  retryButton: { backgroundColor: '#14532d', borderRadius: 8, padding: 8, marginTop: 8, alignItems: 'center' },
  retryText: { color: '#ffffff', fontWeight: '700' },
  body: { fontSize: 13, color: '#1f2937', lineHeight: 19 },
  bodyUrdu: { fontSize: 15, color: '#1f2937', lineHeight: 26, textAlign: 'right', writingDirection: 'rtl' },
  uncertainty: { fontSize: 11, color: '#6b7280', marginTop: 8 },
});

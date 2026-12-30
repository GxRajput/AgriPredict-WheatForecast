import React from 'react';
import { View, Text, FlatList, StyleSheet } from 'react-native';
import { formatPrice, formatSignedChange } from '../JavaScript/format';

/**
 * Shows a forecast path returned by GET /api/v1/forecast/7 or /30.
 * Works with real API responses only; no embedded model weights.
 */
export default function ForecastList({ forecast }) {
  if (!forecast) {
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyText}>No forecast data loaded yet.</Text>
      </View>
    );
  }
  if (forecast.status && forecast.status !== 'OK' && forecast.status !== 'OK_WITH_WARNINGS') {
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyText}>{forecast.message || forecast.status}</Text>
      </View>
    );
  }
  return (
    <FlatList
      data={forecast.forecast}
      keyExtractor={(item) => String(item.lead_day)}
      renderItem={({ item }) => (
        <View style={styles.row}>
          <View style={{ flex: 1 }}>
            <Text style={styles.date}>Day {item.lead_day} · {item.forecast_date}</Text>
            <Text style={styles.interval}>
              Range: {formatPrice(item.lower_interval)} – {formatPrice(item.upper_interval)}
            </Text>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={styles.price}>{formatPrice(item.predicted_price)}</Text>
            <Text style={[styles.change, item.expected_change >= 0 ? styles.up : styles.down]}>
              {formatSignedChange(item.expected_change_pct)}
            </Text>
          </View>
        </View>
      )}
    />
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: '#e5e7eb' },
  date: { fontSize: 14, fontWeight: '600', color: '#1f2937' },
  interval: { fontSize: 12, color: '#6b7280', marginTop: 2 },
  price: { fontSize: 15, fontWeight: '700', color: '#14532d' },
  change: { fontSize: 12, marginTop: 2 },
  up: { color: '#b91c1c' },
  down: { color: '#15803d' },
  empty: { padding: 16, alignItems: 'center' },
  emptyText: { color: '#6b7280' },
});

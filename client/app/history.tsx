import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { FlatList, StyleSheet, Text, View } from 'react-native';
import { HistoryItem, MODE_LABELS } from '../src/models/types';
import { loadHistory } from '../src/storage/history';
import { colors, formatDuration } from '../src/theme';

export default function HistoryScreen() {
  const [items, setItems] = useState<HistoryItem[]>([]);

  useFocusEffect(
    useCallback(() => {
      let active = true;
      loadHistory().then((list) => {
        if (active) setItems(list);
      });
      return () => {
        active = false;
      };
    }, [])
  );

  if (items.length === 0) {
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyText}>아직 기록이 없습니다.</Text>
      </View>
    );
  }

  return (
    <FlatList
      style={styles.container}
      contentContainerStyle={styles.content}
      data={items}
      keyExtractor={(it, i) => `${it.attemptId}-${i}`}
      renderItem={({ item }) => {
        const d = new Date(item.date);
        const dateLabel = `${d.getMonth() + 1}/${d.getDate()}`;
        return (
          <View style={styles.row}>
            <View>
              <Text style={styles.rowTitle}>{MODE_LABELS[item.mode]}</Text>
              <Text style={styles.rowSub}>
                {dateLabel} · {formatDuration(item.durationSec)}
              </Text>
            </View>
            <Text style={styles.rowScore}>
              {item.correct}/{item.total}
            </Text>
          </View>
        );
      }}
    />
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 16 },
  empty: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.bg },
  emptyText: { fontSize: 14, color: colors.textMuted },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  rowTitle: { fontSize: 15, fontWeight: '500', color: colors.text },
  rowSub: { fontSize: 12, color: colors.textFaint, marginTop: 2 },
  rowScore: { fontSize: 16, fontWeight: '500', color: colors.info },
});

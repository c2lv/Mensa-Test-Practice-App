import { router, useLocalSearchParams } from 'expo-router';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { MODE_LABELS, TestMode } from '../src/models/types';
import { useQuizStore } from '../src/store/quizStore';
import { colors, formatDuration } from '../src/theme';

export default function ResultScreen() {
  const params = useLocalSearchParams<{
    mode: TestMode;
    correct: string;
    total: string;
    durationSec: string;
  }>();

  const correct = Number(params.correct ?? 0);
  const total = Number(params.total ?? 0);
  const durationSec = Number(params.durationSec ?? 0);
  const mode = (params.mode ?? 'daily') as TestMode;
  const rate = total > 0 ? Math.round((correct / total) * 100) : 0;

  function goHome() {
    useQuizStore.getState().reset();
    router.replace('/');
  }

  return (
    <View style={styles.container}>
      <View style={styles.scoreBox}>
        <Text style={styles.scoreNum}>
          {correct}
          <Text style={styles.scoreDen}>/{total}</Text>
        </Text>
        <Text style={styles.scoreLabel}>맞힌 문제</Text>
      </View>

      <View style={styles.rows}>
        <Row label="정답률" value={`${rate}%`} />
        <Row label="소요 시간" value={formatDuration(durationSec)} />
        <Row label="모드" value={MODE_LABELS[mode]} />
      </View>

      <View style={styles.nav}>
        <Pressable style={styles.navBtn} onPress={goHome}>
          <Text style={styles.navBtnText}>다시 풀기</Text>
        </Pressable>
        <Pressable style={[styles.navBtn, styles.navBtnPrimary]} onPress={goHome}>
          <Text style={styles.navBtnPrimaryText}>홈으로</Text>
        </Pressable>
      </View>
    </View>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={styles.rowValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, padding: 16 },
  scoreBox: { alignItems: 'center', marginVertical: 32 },
  scoreNum: { fontSize: 56, fontWeight: '500', color: colors.text },
  scoreDen: { fontSize: 24, color: colors.textMuted },
  scoreLabel: { fontSize: 13, color: colors.textMuted, marginTop: 4 },
  rows: { marginBottom: 24 },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  rowLabel: { fontSize: 14, color: colors.textMuted },
  rowValue: { fontSize: 14, fontWeight: '500', color: colors.text },
  nav: { flexDirection: 'row', gap: 10, marginTop: 'auto' },
  navBtn: {
    flex: 1,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    paddingVertical: 14,
    alignItems: 'center',
  },
  navBtnText: { fontSize: 15, color: colors.textMuted },
  navBtnPrimary: { borderColor: colors.info, backgroundColor: colors.infoBg },
  navBtnPrimaryText: { fontSize: 15, fontWeight: '500', color: colors.info },
});

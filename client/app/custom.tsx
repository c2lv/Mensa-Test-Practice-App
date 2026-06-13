import { Image } from 'expo-image';
import { router } from 'expo-router';
import { useState, type ReactNode } from 'react';
import {
  ActivityIndicator,
  Alert,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Difficulty, TestConfig } from '../src/models/types';
import { repository } from '../src/repositories';
import { useQuizStore } from '../src/store/quizStore';
import { colors } from '../src/theme';

const COUNTS = [10, 20, 30];
const TIMES: { label: string; sec: number | null }[] = [
  { label: '없음', sec: null },
  { label: '20분', sec: 20 * 60 },
  { label: '40분', sec: 40 * 60 },
];
const DIFFS: { label: string; value: Difficulty }[] = [
  { label: '하', value: 'easy' },
  { label: '중', value: 'medium' },
  { label: '상', value: 'hard' },
];

export default function CustomScreen() {
  const [count, setCount] = useState(20);
  const [timeIdx, setTimeIdx] = useState(1);
  const [diff, setDiff] = useState<Difficulty>('medium');
  const [loading, setLoading] = useState(false);

  async function start() {
    const config: TestConfig = {
      count,
      timeLimitSec: TIMES[timeIdx].sec,
      difficulty: diff,
    };
    setLoading(true);
    try {
      const testSet = await repository.getTest('custom', config);
      const first = testSet.questions[0];
      if (first) {
        await Image.prefetch([first.questionImageUrl, ...first.optionImageUrls]);
      }
      testSet.questions.slice(1).forEach((q) => {
        Image.prefetch([q.questionImageUrl, ...q.optionImageUrls]);
      });
      useQuizStore.getState().startTest(testSet);
      router.replace('/quiz');
    } catch {
      Alert.alert('오류', '문제를 불러오지 못했습니다. 다시 시도해 주세요.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <View style={styles.container}>
      <Block label="문제 수">
        {COUNTS.map((c) => (
          <Chip key={c} label={String(c)} on={count === c} onPress={() => setCount(c)} />
        ))}
      </Block>

      <Block label="시간 제한">
        {TIMES.map((t, i) => (
          <Chip key={t.label} label={t.label} on={timeIdx === i} onPress={() => setTimeIdx(i)} />
        ))}
      </Block>

      <Block label="난이도">
        {DIFFS.map((d) => (
          <Chip key={d.value} label={d.label} on={diff === d.value} onPress={() => setDiff(d.value)} />
        ))}
      </Block>

      <Pressable
        style={[styles.startBtn, loading && styles.startBtnDisabled]}
        onPress={start}
        disabled={loading}
      >
        {loading ? (
          <ActivityIndicator color={colors.info} />
        ) : (
          <Text style={styles.startBtnText}>시작하기</Text>
        )}
      </Pressable>
    </View>
  );
}

function Block({ label, children }: { label: string; children: ReactNode }) {
  return (
    <View style={styles.block}>
      <Text style={styles.blockLabel}>{label}</Text>
      <View style={styles.chipRow}>{children}</View>
    </View>
  );
}

function Chip({ label, on, onPress }: { label: string; on: boolean; onPress: () => void }) {
  return (
    <Pressable style={[styles.chip, on && styles.chipOn]} onPress={onPress}>
      <Text style={[styles.chipText, on && styles.chipTextOn]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, padding: 16 },
  block: { marginBottom: 20 },
  blockLabel: { fontSize: 13, color: colors.textMuted, marginBottom: 8 },
  chipRow: { flexDirection: 'row', gap: 8 },
  chip: {
    flex: 1,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    paddingVertical: 12,
    alignItems: 'center',
  },
  chipOn: { borderWidth: 2, borderColor: colors.info },
  chipText: { fontSize: 14, color: colors.textMuted },
  chipTextOn: { color: colors.info, fontWeight: '500' },
  startBtn: {
    marginTop: 'auto',
    borderWidth: 1,
    borderColor: colors.info,
    backgroundColor: colors.infoBg,
    borderRadius: 8,
    paddingVertical: 16,
    alignItems: 'center',
  },
  startBtnDisabled: { opacity: 0.6 },
  startBtnText: { fontSize: 16, fontWeight: '500', color: colors.info },
});

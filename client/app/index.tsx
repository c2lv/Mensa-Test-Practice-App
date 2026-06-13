import { Ionicons } from '@expo/vector-icons';
import { Image } from 'expo-image';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { MODE_LABELS, TestConfig, TestMode } from '../src/models/types';
import { repository } from '../src/repositories';
import { useQuizStore } from '../src/store/quizStore';
import { colors, MODE_STYLE } from '../src/theme';

export default function HomeScreen() {
  const [loading, setLoading] = useState(false);
  const [showSpecial, setShowSpecial] = useState(false);

  // 화면에 들어올 때마다 특별 테스트 활성 여부를 확인한다.
  useFocusEffect(
    useCallback(() => {
      let active = true;
      repository.hasSpecialTest().then((has) => {
        if (active) setShowSpecial(has);
      });
      return () => {
        active = false;
      };
    }, [])
  );

  async function startTestFlow(mode: TestMode, config?: TestConfig) {
    setLoading(true);
    try {
      const testSet = await repository.getTest(mode, config);
      // 첫 문제 이미지는 먼저 받아 진입 직후 끊김을 없앤다.
      const first = testSet.questions[0];
      if (first) {
        await Image.prefetch([first.questionImageUrl, ...first.optionImageUrls]);
      }
      // 나머지는 백그라운드로 미리 받아둔다.
      testSet.questions.slice(1).forEach((q) => {
        Image.prefetch([q.questionImageUrl, ...q.optionImageUrls]);
      });
      useQuizStore.getState().startTest(testSet);
      router.push('/quiz');
    } catch {
      Alert.alert('오류', '문제를 불러오지 못했습니다. 다시 시도해 주세요.');
    } finally {
      setLoading(false);
    }
  }

  function onPressMode(mode: TestMode) {
    if (mode === 'custom') {
      router.push('/custom');
    } else {
      startTestFlow(mode);
    }
  }

  const modes: TestMode[] = ['daily', 'mock', 'custom'];
  if (showSpecial) modes.push('special');

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <Pressable style={styles.historyLink} onPress={() => router.push('/history')}>
          <Ionicons name="time-outline" size={18} color={colors.textMuted} />
          <Text style={styles.historyText}>기록 보기</Text>
        </Pressable>

        {modes.map((mode) => {
          const s = MODE_STYLE[mode];
          return (
            <Pressable
              key={mode}
              style={styles.card}
              onPress={() => onPressMode(mode)}
              disabled={loading}
            >
              <Ionicons name={s.icon} size={24} color={s.color} />
              <View style={styles.cardText}>
                <Text style={styles.cardTitle}>{MODE_LABELS[mode]}</Text>
                <Text style={styles.cardDesc}>{s.desc}</Text>
              </View>
              <Ionicons name="chevron-forward" size={20} color={colors.textFaint} />
            </Pressable>
          );
        })}
      </ScrollView>

      {loading && (
        <View style={styles.overlay}>
          <ActivityIndicator size="large" color={colors.primary} />
          <Text style={styles.overlayText}>문제 불러오는 중…</Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg },
  scroll: { padding: 16 },
  historyLink: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-end',
    gap: 4,
    marginBottom: 12,
  },
  historyText: { fontSize: 13, color: colors.textMuted },
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    backgroundColor: colors.bg,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
  },
  cardText: { flex: 1 },
  cardTitle: { fontSize: 16, fontWeight: '500', color: colors.text },
  cardDesc: { fontSize: 13, color: colors.textMuted, marginTop: 2 },
  overlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(255,255,255,0.7)',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
  },
  overlayText: { fontSize: 14, color: colors.textMuted },
});

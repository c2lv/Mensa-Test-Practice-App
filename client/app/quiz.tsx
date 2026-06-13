import { Image } from 'expo-image';
import { router } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import {
  Alert,
  Pressable,
  StyleSheet,
  Text,
  View,
  useWindowDimensions,
} from 'react-native';
import { addHistory } from '../src/storage/history';
import { repository } from '../src/repositories';
import { useQuizStore } from '../src/store/quizStore';
import { colors, formatClock } from '../src/theme';

export default function QuizScreen() {
  const { width } = useWindowDimensions();
  const testSet = useQuizStore((s) => s.testSet);
  const answers = useQuizStore((s) => s.answers);
  const currentIndex = useQuizStore((s) => s.currentIndex);
  const startedAt = useQuizStore((s) => s.startedAt);
  const select = useQuizStore((s) => s.select);
  const goNext = useQuizStore((s) => s.goNext);
  const goPrev = useQuizStore((s) => s.goPrev);
  const goTo = useQuizStore((s) => s.goTo);

  const [remaining, setRemaining] = useState<number | null>(null);
  const submittingRef = useRef(false);

  // 타이머: 시간 제한이 있을 때만. 0이 되면 자동 제출.
  useEffect(() => {
    if (!testSet || testSet.timeLimitSec == null) return;
    const limit = testSet.timeLimitSec;
    const tick = () => {
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      const left = Math.max(0, limit - elapsed);
      setRemaining(left);
      if (left <= 0) submit();
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [testSet, startedAt]);

  if (!testSet) {
    // 스토어가 비어 있으면(직접 진입 등) 홈으로 되돌린다.
    return (
      <View style={styles.center}>
        <Text style={styles.muted}>진행 중인 테스트가 없습니다.</Text>
        <Pressable style={styles.primaryBtn} onPress={() => router.replace('/')}>
          <Text style={styles.primaryBtnText}>홈으로</Text>
        </Pressable>
      </View>
    );
  }

  const total = testSet.questions.length;
  const question = testSet.questions[currentIndex];
  const selected = answers[currentIndex];
  const isLast = currentIndex === total - 1;
  const optionSize = (width - 16 * 2 - 10) / 2; // 좌우 패딩 + 간격
  const unanswered = answers.filter((a) => a === -1).length;

  function goToFirstUnanswered() {
    const idx = answers.findIndex((a) => a === -1);
    if (idx >= 0) goTo(idx);
  }

  // 미응답이 있으면 실수 제출을 막기 위해 확인을 받는다.
  function confirmSubmit() {
    if (unanswered > 0) {
      Alert.alert(
        '제출하시겠어요?',
        `아직 답하지 않은 문제가 ${unanswered}개 있습니다.`,
        [
          { text: '미응답으로 이동', onPress: goToFirstUnanswered },
          { text: '제출', style: 'destructive', onPress: submit },
          { text: '취소', style: 'cancel' },
        ]
      );
    } else {
      submit();
    }
  }

  async function submit() {
    if (submittingRef.current) return;
    submittingRef.current = true;
    try {
      const result = await repository.submitAnswers(testSet!.attemptId, answers);
      await addHistory({ ...result, date: new Date().toISOString() });
      router.replace({
        pathname: '/result',
        params: {
          mode: result.mode,
          correct: String(result.correct),
          total: String(result.total),
          durationSec: String(result.durationSec),
        },
      });
    } catch {
      submittingRef.current = false;
    }
  }

  return (
    <View style={styles.container}>
      <View style={styles.topBar}>
        <View style={styles.topLeft}>
          <Text style={styles.progress}>
            문제 {currentIndex + 1} / {total}
          </Text>
          {unanswered > 0 && (
            <Pressable style={styles.unansweredBadge} onPress={goToFirstUnanswered}>
              <Text style={styles.unansweredText}>미응답 {unanswered}</Text>
            </Pressable>
          )}
        </View>
        {remaining != null && (
          <Text style={styles.timer}>⏱ {formatClock(remaining)}</Text>
        )}
      </View>

      <Image
        style={styles.questionImage}
        source={{ uri: question.questionImageUrl }}
        contentFit="contain"
        transition={150}
      />

      <View style={styles.optionGrid}>
        {question.optionImageUrls.map((uri, i) => {
          const isSel = selected === i;
          return (
            <Pressable
              key={i}
              onPress={() => select(i)}
              style={[
                styles.option,
                { width: optionSize, height: optionSize },
                isSel && styles.optionSelected,
              ]}
            >
              <Image
                style={styles.optionImage}
                source={{ uri }}
                contentFit="contain"
                transition={150}
              />
            </Pressable>
          );
        })}
      </View>

      <View style={styles.nav}>
        <Pressable
          style={[styles.navBtn, currentIndex === 0 && styles.navBtnDisabled]}
          onPress={goPrev}
          disabled={currentIndex === 0}
        >
          <Text style={styles.navBtnText}>이전</Text>
        </Pressable>
        {isLast ? (
          <Pressable style={[styles.navBtn, styles.navBtnPrimary]} onPress={confirmSubmit}>
            <Text style={styles.navBtnPrimaryText}>제출</Text>
          </Pressable>
        ) : (
          <Pressable style={[styles.navBtn, styles.navBtnPrimary]} onPress={goNext}>
            <Text style={styles.navBtnPrimaryText}>다음</Text>
          </Pressable>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, padding: 16 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 16 },
  muted: { fontSize: 14, color: colors.textMuted },
  topBar: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  topLeft: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  unansweredBadge: {
    backgroundColor: colors.surface,
    borderRadius: 12,
    paddingHorizontal: 8,
    paddingVertical: 2,
  },
  unansweredText: { fontSize: 12, color: colors.textMuted },
  progress: { fontSize: 13, color: colors.textMuted },
  timer: { fontSize: 14, fontWeight: '500', color: colors.info },
  questionImage: {
    width: '100%',
    aspectRatio: 3 / 2,
    backgroundColor: colors.surface,
    borderRadius: 8,
    marginBottom: 14,
  },
  optionGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    justifyContent: 'space-between',
  },
  option: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    overflow: 'hidden',
  },
  optionSelected: { borderWidth: 2, borderColor: colors.info, backgroundColor: colors.infoBg },
  optionImage: { width: '100%', height: '100%' },
  nav: { flexDirection: 'row', gap: 10, marginTop: 'auto' },
  navBtn: {
    flex: 1,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    paddingVertical: 14,
    alignItems: 'center',
  },
  navBtnDisabled: { opacity: 0.4 },
  navBtnText: { fontSize: 15, color: colors.textMuted },
  navBtnPrimary: { borderColor: colors.info, backgroundColor: colors.infoBg },
  navBtnPrimaryText: { fontSize: 15, fontWeight: '500', color: colors.info },
  primaryBtn: {
    borderWidth: 1,
    borderColor: colors.info,
    backgroundColor: colors.infoBg,
    borderRadius: 8,
    paddingHorizontal: 24,
    paddingVertical: 12,
  },
  primaryBtnText: { fontSize: 15, fontWeight: '500', color: colors.info },
});

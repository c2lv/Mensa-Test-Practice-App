import {
  Question,
  TestConfig,
  TestMode,
  TestResult,
  TestSet,
} from '../models/types';
import { TestRepository } from './testRepository';

// 서버 없이 개발하기 위한 목 구현.
// 정답 키는 화면으로 내려보내지 않고, 이 클래스 내부에서만 들고 채점한다.

const placeholder = (label: string) =>
  `https://placehold.co/600x400/EEEEEE/333333?text=${encodeURIComponent(label)}`;

const MODE_DEFAULTS: Record<TestMode, { count: number; timeLimitSec: number | null }> = {
  daily: { count: 10, timeLimitSec: null },
  mock: { count: 25, timeLimitSec: 30 * 60 },
  custom: { count: 20, timeLimitSec: null }, // config로 덮어쓴다
  special: { count: 15, timeLimitSec: 15 * 60 },
};

interface AttemptState {
  mode: TestMode;
  answerKey: number[];
  startedAtMs: number;
}

export class MockRepository implements TestRepository {
  private attempts = new Map<string, AttemptState>();

  async getTest(mode: TestMode, config?: TestConfig): Promise<TestSet> {
    const base = MODE_DEFAULTS[mode];
    const count = mode === 'custom' && config ? config.count : base.count;
    const timeLimitSec =
      mode === 'custom' && config ? config.timeLimitSec : base.timeLimitSec;

    const questions: Question[] = [];
    const answerKey: number[] = [];
    for (let i = 0; i < count; i++) {
      const n = i + 1;
      questions.push({
        questionId: `q${n}`,
        questionImageUrl: placeholder(`Question ${n}`),
        optionImageUrls: [
          placeholder(`Q${n} - A`),
          placeholder(`Q${n} - B`),
          placeholder(`Q${n} - C`),
          placeholder(`Q${n} - D`),
        ],
      });
      answerKey.push(Math.floor(Math.random() * 4));
    }

    const attemptId = `mock-${Date.now()}`;
    this.attempts.set(attemptId, { mode, answerKey, startedAtMs: Date.now() });

    // 서버 지연을 흉내내 로딩 상태를 확인할 수 있게 한다.
    await delay(300);
    return { attemptId, mode, timeLimitSec, questions };
  }

  async submitAnswers(attemptId: string, answers: number[]): Promise<TestResult> {
    const attempt = this.attempts.get(attemptId);
    if (!attempt) {
      throw new Error(`알 수 없는 attemptId: ${attemptId}`);
    }
    let correct = 0;
    attempt.answerKey.forEach((ans, i) => {
      if (answers[i] === ans) correct += 1;
    });
    const durationSec = Math.round((Date.now() - attempt.startedAtMs) / 1000);
    this.attempts.delete(attemptId);
    await delay(200);
    return {
      attemptId,
      mode: attempt.mode,
      total: attempt.answerKey.length,
      correct,
      durationSec,
    };
  }

  async hasSpecialTest(): Promise<boolean> {
    // 목에서는 특별 테스트를 노출해 화면을 확인할 수 있게 true로 둔다.
    return true;
  }
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

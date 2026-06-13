import { create } from 'zustand';
import { TestSet } from '../models/types';

// 진행 중인 한 판의 상태. 답 수정·이전/다음 이동을 여기서 관리한다.
interface QuizState {
  testSet: TestSet | null;
  answers: number[]; // 보기 인덱스(0~3), 미응답은 -1
  currentIndex: number;
  startedAt: number; // epoch ms
  startTest: (testSet: TestSet) => void;
  select: (optionIndex: number) => void;
  goNext: () => void;
  goPrev: () => void;
  goTo: (index: number) => void;
  reset: () => void;
}

export const useQuizStore = create<QuizState>((set, get) => ({
  testSet: null,
  answers: [],
  currentIndex: 0,
  startedAt: 0,

  startTest: (testSet) =>
    set({
      testSet,
      answers: new Array(testSet.questions.length).fill(-1),
      currentIndex: 0,
      startedAt: Date.now(),
    }),

  select: (optionIndex) => {
    const { answers, currentIndex } = get();
    const next = [...answers];
    next[currentIndex] = optionIndex;
    set({ answers: next });
  },

  goNext: () => {
    const { currentIndex, testSet } = get();
    if (testSet && currentIndex < testSet.questions.length - 1) {
      set({ currentIndex: currentIndex + 1 });
    }
  },

  goPrev: () => {
    const { currentIndex } = get();
    if (currentIndex > 0) set({ currentIndex: currentIndex - 1 });
  },

  goTo: (index) => set({ currentIndex: index }),

  reset: () => set({ testSet: null, answers: [], currentIndex: 0, startedAt: 0 }),
}));

import { Ionicons } from '@expo/vector-icons';
import { TestMode } from './models/types';

export const colors = {
  bg: '#FFFFFF',
  surface: '#F1EFE8',
  border: '#E0DED6',
  text: '#1A1A18',
  textMuted: '#5F5E5A',
  textFaint: '#9A988F',
  primary: '#534AB7',
  info: '#185FA5',
  infoBg: '#E6F1FB',
};

type IconName = keyof typeof Ionicons.glyphMap;

// 목업의 모드별 색·아이콘과 맞춘다.
export const MODE_STYLE: Record<TestMode, { color: string; icon: IconName; desc: string }> = {
  daily: { color: '#0F6E56', icon: 'cafe-outline', desc: '10문제 · 가볍게' },
  mock: { color: '#185FA5', icon: 'clipboard-outline', desc: '25문제 · 30분' },
  custom: { color: '#534AB7', icon: 'options-outline', desc: '직접 설정' },
  special: { color: '#993C1D', icon: 'sparkles-outline', desc: '이벤트 시 노출' },
};

export function formatClock(totalSec: number): string {
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function formatDuration(totalSec: number): string {
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return `${m}분 ${s}초`;
}

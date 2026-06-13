import { Stack } from 'expo-router';
import { colors } from '../src/theme';

export default function RootLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: colors.bg },
        headerTintColor: colors.text,
        headerShadowVisible: false,
        contentStyle: { backgroundColor: colors.bg },
      }}
    >
      <Stack.Screen name="index" options={{ title: '멘사 연습' }} />
      <Stack.Screen name="custom" options={{ title: '커스텀 테스트' }} />
      {/* 풀이·결과는 테스트 중 실수 방지를 위해 뒤로가기를 막는다 */}
      <Stack.Screen
        name="quiz"
        options={{ title: '', headerBackVisible: false, gestureEnabled: false }}
      />
      <Stack.Screen
        name="result"
        options={{ title: '결과', headerBackVisible: false, gestureEnabled: false }}
      />
      <Stack.Screen name="history" options={{ title: '기록' }} />
    </Stack>
  );
}

import { WeatherWidget } from '@/components/tool-ui/weather-widget/runtime';
import type { WeatherCardData } from '@/features/generative-ui/types';

interface WeatherCardProps {
  weather: WeatherCardData;
}

export function WeatherCard({ weather }: WeatherCardProps) {
  return <WeatherWidget {...weather} />;
}

import { MapCarousel } from '@/components/ui/map-carousel';
import type { MapCardData } from '@/features/generative-ui/types';

interface MapCardProps {
  map: MapCardData;
}

export function MapCard({ map }: MapCardProps) {
  return <MapCarousel {...map} />;
}

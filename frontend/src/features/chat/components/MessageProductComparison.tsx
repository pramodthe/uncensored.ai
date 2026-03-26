import { ProductComparison } from '@/components/message-parts/ProductComparison';
import type { ProductComparisonData } from '@/features/chat/types';

interface MessageProductComparisonProps {
  comparison: ProductComparisonData;
  onFollowup: (prompt: string) => void;
}

export function MessageProductComparison({
  comparison,
  onFollowup,
}: MessageProductComparisonProps) {
  return (
    <ProductComparison
      comparison={comparison}
      onFollowup={onFollowup}
      variant="chat"
    />
  );
}

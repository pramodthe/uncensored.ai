import { RefinementActionChips } from '@/components/message-parts/RefinementActionChips';
import type { RefinementAction } from '@/features/chat/types';

interface MessageRefinementActionsProps {
  actions: RefinementAction[];
  onAction: (prompt: string) => void;
}

export function MessageRefinementActions({
  actions,
  onAction,
}: MessageRefinementActionsProps) {
  return (
    <RefinementActionChips
      actions={actions}
      onAction={onAction}
      variant="chat"
    />
  );
}

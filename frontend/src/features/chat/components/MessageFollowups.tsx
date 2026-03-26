import { FollowUpSuggestions } from '@/features/chat/components/FollowUpSuggestions';

interface MessageFollowupsProps {
  suggestions: string[];
  onFollowup: (question: string) => void;
}

export function MessageFollowups({ suggestions, onFollowup }: MessageFollowupsProps) {
  return <FollowUpSuggestions suggestions={suggestions} onSuggestClick={onFollowup} />;
}

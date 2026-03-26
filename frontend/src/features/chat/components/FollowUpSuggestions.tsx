import { FollowupPromptList } from '@/components/message-parts/FollowupPromptList';

interface FollowUpSuggestionsProps {
  suggestions: string[];
  onSuggestClick: (suggestion: string) => void;
  isLoading?: boolean;
}

export function FollowUpSuggestions({
  suggestions,
  onSuggestClick,
  isLoading = false,
}: FollowUpSuggestionsProps) {
  return (
    <FollowupPromptList
      suggestions={suggestions}
      onFollowup={onSuggestClick}
      isLoading={isLoading}
      variant="chat"
    />
  );
}

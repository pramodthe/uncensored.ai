import { MessageResponse } from '@/components/ai-elements/message';

interface MessageTextPartProps {
  content: string;
  isStreaming?: boolean;
}

export function MessageTextPart({ content, isStreaming = false }: MessageTextPartProps) {
  if (!content.trim()) {
    return null;
  }

  return <MessageResponse isAnimating={isStreaming}>{content}</MessageResponse>;
}

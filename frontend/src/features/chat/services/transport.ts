import { DefaultChatTransport } from 'ai';
import { env } from '@/app/config/env';
import type { ChatUIMessage } from '@/features/chat/types';

export function createChatTransport() {
  return new DefaultChatTransport<ChatUIMessage>({
    api: `${env.apiBaseUrl}/api/chat/stream`,
  });
}

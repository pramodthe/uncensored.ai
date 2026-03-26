export type { SourceRef } from '@/features/citations/types';
export type { ProductCard, SponsoredOffer, SponsoredOffersMeta } from '@/features/offers/types';
export type {
  AttachmentItem,
  AssistantTurnMeta,
  AppDataParts,
  AppTools,
  ChatUIMessage,
  RefinementAction,
} from '@/features/chat/types';

import type { SourceRef } from '@/features/citations/types';

// Legacy interfaces kept for compatibility with existing mock data and helper files.
export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceRef[];
  followUpSuggestions?: string[];
}

export type Source = SourceRef;

export interface SearchResult {
  id: string;
  title: string;
  url: string;
  domain: string;
  snippet: string;
  date?: string;
  thumbnail?: string;
  iconLetter: string;
  iconColor: string;
}

export interface AutocompleteSuggestion {
  id: string;
  text: string;
  type: 'suggestion' | 'search';
}

export interface ChatState {
  messages: Message[];
  isLoading: boolean;
  isSearching: boolean;
}

import type {
  AttachmentItem,
  ChatUIMessage,
  RefinementAction,
} from '@/features/chat/types';
import type { SourceRef } from '@/features/citations/types';

export function getMessageText(message: ChatUIMessage): string {
  return message.parts
    .filter((part) => part.type === 'text')
    .map((part) => part.text)
    .join('');
}

export function getMessageSources(message: ChatUIMessage): SourceRef[] {
  const sourcePart = [...message.parts]
    .reverse()
    .find((part) => part.type === 'data-sources');

  if (!sourcePart || sourcePart.type !== 'data-sources') {
    return [];
  }

  return sourcePart.data.map((source, index) => ({
    ...source,
    citationIndex: index + 1,
  }));
}

export function getMessageFollowups(message: ChatUIMessage): string[] {
  const followupsPart = [...message.parts]
    .reverse()
    .find((part) => part.type === 'data-followups');

  if (!followupsPart || followupsPart.type !== 'data-followups') {
    return [];
  }

  return followupsPart.data;
}

export function getMessageRefinements(message: ChatUIMessage): RefinementAction[] {
  const refinementsPart = [...message.parts]
    .reverse()
    .find((part) => part.type === 'data-refinements');

  if (!refinementsPart || refinementsPart.type !== 'data-refinements') {
    return [];
  }

  return refinementsPart.data;
}

export function getMessageAttachments(message: ChatUIMessage): AttachmentItem[] {
  const attachmentsPart = [...message.parts]
    .reverse()
    .find((part) => part.type === 'data-attachments');

  if (attachmentsPart && attachmentsPart.type === 'data-attachments') {
    return attachmentsPart.data;
  }

  return getMessageSources(message).map((source) => ({
    id: source.id,
    kind: 'source',
    title: source.title,
    url: source.url,
    previewUrl: source.thumbnail,
    subtitle: source.domain,
  }));
}

export function getMessageSearchToolParts(message: ChatUIMessage) {
  return message.parts.filter((part) => part.type === 'tool-exa_search');
}

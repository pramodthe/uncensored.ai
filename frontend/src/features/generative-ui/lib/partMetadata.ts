export interface GenerativePartMetadata {
  title: string;
  description: string;
}

export const generativePartMetadata: Record<string, GenerativePartMetadata> = {
  'tool-display_weather': {
    title: 'Weather card',
    description: 'Rendered from the backend weather tool output.',
  },
  'tool-show_product_comparison': {
    title: 'Comparison card',
    description: 'Rendered from the backend comparison tool output.',
  },
  'data-products': {
    title: 'Product grid',
    description: 'Rendered from backend ranked product results.',
  },
  'data-attachments': {
    title: 'Attachment gallery',
    description: 'Rendered from backend attachment or linked asset payloads.',
  },
};

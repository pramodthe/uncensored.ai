# Generative UI

This folder holds frontend components that render structured backend message parts.

## Backend to frontend mapping

- `tool-display_weather` -> `components/WeatherCard.tsx`
- `tool-show_product_comparison` -> `components/ProductComparisonCard.tsx`
- `data-attachments` -> `components/AttachmentGallery.tsx`

## Main entrypoints

- `types/index.ts`: shared UI-facing schemas for backend tool outputs and data parts
- `lib/partMetadata.ts`: registry-style documentation for supported generative parts
- `renderers/GenerativePartRenderer.tsx`: single switchboard that maps streamed parts to UI components

When the backend introduces a new structured part, add the shape in `types/index.ts`, add metadata in `lib/partMetadata.ts`, then render it from `renderers/GenerativePartRenderer.tsx`.

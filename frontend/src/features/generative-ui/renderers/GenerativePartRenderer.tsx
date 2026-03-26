import { AttachmentGallery } from '@/features/generative-ui/components/AttachmentGallery';
import { ProductComparisonCard } from '@/features/generative-ui/components/ProductComparisonCard';
import { StockPriceCard } from '@/features/generative-ui/components/StockPriceCard';
import { WeatherCard } from '@/features/generative-ui/components/WeatherCard';
import { MapCard } from '@/features/generative-ui/components/MapCard';
import { FinancialsCard } from '@/features/generative-ui/components/FinancialsCard';
import { StockNews } from '@/features/generative-ui/components/StockNews';
import { MarketHeatmap } from '@/features/generative-ui/components/MarketHeatmap';
import { StockScreener } from '@/features/generative-ui/components/StockScreener';
import type { ChatUIMessage } from '@/features/generative-ui/types';
import { MessageTextPart } from '@/features/chat/components/MessageTextPart';

type MessagePart = ChatUIMessage['parts'][number];

interface GenerativePartRendererProps {
  part: MessagePart;
  message: ChatUIMessage;
  index: number;
  onFollowup: (question: string) => void;
  isStreaming?: boolean;
}

export function GenerativePartRenderer({
  part,
  message,
  index,
  onFollowup,
  isStreaming = false,
}: GenerativePartRendererProps) {
  switch (part.type) {
    case 'tool-exa_search':
    case 'data-followups':
    case 'data-refinements':
      return null;

    case 'tool-show_product_comparison':
      if (part.state !== 'output-available') {
        return null;
      }

      return (
        <ProductComparisonCard
          key={`${message.id}-product-comparison-${index}`}
          comparison={part.output}
          onFollowup={onFollowup}
        />
      );

    case 'tool-display_weather':
      if (part.state !== 'output-available') {
        return null;
      }
      return <WeatherCard key={`${message.id}-weather-tool-${index}`} weather={part.output} />;

    case 'data-weather':
      return null;

    case 'tool-display_stock_price':
      if (part.state !== 'output-available') {
        return null;
      }
      return <StockPriceCard key={`${message.id}-stock-price-${index}`} stock={part.output} />;

    case 'tool-display_financials':
      if (part.state !== 'output-available') {
        return null;
      }
      return <FinancialsCard key={`${message.id}-financials-${index}`} data={part.output} />;
    
    case 'tool-display_stock_news':
      if (part.state !== 'output-available') {
        return null;
      }
      return <StockNews key={`${message.id}-stock-news-${index}`} data={part.output} />;

    case 'tool-display_market_heatmap':
      if (part.state !== 'output-available') {
        return null;
      }
      return <MarketHeatmap key={`${message.id}-market-heatmap-${index}`} data={part.output} />;

    case 'tool-display_stock_screener':
      if (part.state !== 'output-available') {
        return null;
      }
      return <StockScreener key={`${message.id}-stock-screener-${index}`} data={part.output} />;

    case 'tool-show_map_carousel':
      if (part.state !== 'output-available') {
        return null;
      }
      return <MapCard key={`${message.id}-map-tool-${index}`} map={part.output} />;

    case 'data-map':
      return null;

    case 'text':
      return (
        <MessageTextPart
          key={`${message.id}-text-${index}`}
          content={part.text}
          isStreaming={isStreaming}
        />
      );

    case 'data-sources':
      return null;

    case 'data-sponsoredOffersMeta':
    case 'data-sponsoredOffers':
      return null;

    case 'data-stockPrice':
      if (!part.data) {
        return null;
      }
      return <StockPriceCard key={`${message.id}-stock-price`} stock={part.data} />;

    case 'data-attachments':
      return <AttachmentGallery key={`${message.id}-attachments`} attachments={part.data} />;

    case 'source-url':
    case 'step-start':
      return null;

    default:
      return null;
  }
}

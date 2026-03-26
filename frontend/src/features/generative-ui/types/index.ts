import type { UIMessage } from 'ai';

import type { SourceRef } from '@/features/citations/types';
import type { ProductCard, SponsoredOffer, SponsoredOffersMeta } from '@/features/offers/types';

export interface RefinementAction {
  id: string;
  label: string;
  prompt: string;
  kind: 'filter' | 'compare' | 'summarize' | 'followup';
}

export interface AttachmentItem {
  id: string;
  kind: 'source' | 'image' | 'file' | 'link';
  title: string;
  url: string;
  previewUrl?: string;
  subtitle?: string;
}

export interface ProductComparisonItem {
  name: string;
  highlights: string[];
}

export interface ProductComparisonData {
  title: string;
  items: ProductComparisonItem[];
  followUpPrompts: string[];
}

export type WeatherConditionCode =
  | 'clear'
  | 'partly-cloudy'
  | 'cloudy'
  | 'overcast'
  | 'fog'
  | 'drizzle'
  | 'rain'
  | 'heavy-rain'
  | 'thunderstorm'
  | 'snow'
  | 'sleet'
  | 'hail'
  | 'windy';

export interface WeatherForecastDay {
  label: string;
  tempMin: number;
  tempMax: number;
  conditionCode: WeatherConditionCode;
}

export interface WeatherCardData {
  version: '3.1';
  id: string;
  location: {
    name: string;
  };
  units: {
    temperature: 'celsius' | 'fahrenheit';
  };
  current: {
    temperature: number;
    tempMin: number;
    tempMax: number;
    conditionCode: WeatherConditionCode;
    windSpeed?: number;
    precipitationLevel?: 'none' | 'light' | 'moderate' | 'heavy';
    visibility?: number;
  };
  forecast: WeatherForecastDay[];
  time: {
    localTimeOfDay: number;
  };
  updatedAt?: string;
}

export interface MapLocation {
  id?: string;
  name?: string;
  subtitle?: string;
  image?: string;
  price?: number;
  priceLabel?: string;
  priceSubtext?: string;
  rating?: number;
  coordinates: [number, number];
  link?: string;
}

export interface MapCardData {
  data: {
    locations: MapLocation[];
    center: [number, number];
    zoom: number;
    mapStyle: 'voyager' | 'voyager-smooth' | 'positron' | 'dark-matter' | 'openstreetmap';
    title: string;
  };
  appearance: {
    mapHeight: string;
    displayMode: 'inline' | 'pip' | 'fullscreen';
  };
}

export interface StockPriceData {
  ticker: string;
  name: string;
  price: number;
  dayChange: number;
  dayChangePercent: number;
  currency: string;
  marketTime: number;
  marketState: string;
  open: number;
  high: number;
  low: number;
  volume: string;
  marketCap: string;
  exchange: string;
  tradingViewSymbol: string;
  chartData: Array<{
    time: string;
    price: number;
  }>;
  status?: string;
}

export interface AssistantTurnMeta {
  followups: string[];
  sourceIndexMap: Record<string, number>;
}

export type AppDataParts = {
  sources: SourceRef[];
  followups: string[];
  products: ProductCard[];
  sponsoredOffers: SponsoredOffer[];
  sponsoredOffersMeta: SponsoredOffersMeta | null;
  refinements: RefinementAction[];
  attachments: AttachmentItem[];
  weather: WeatherCardData | null;
  stockPrice: StockPriceData | null;
  map: MapCardData | null;
};

export type AppTools = {
  exa_search: {
    input: {
      query: string;
    };
    output: {
      results: SourceRef[];
      count: number;
      products: ProductCard[];
    };
  };
  show_product_comparison: {
    input: {
      query: string;
      items: string[];
    };
    output: ProductComparisonData;
  };
  display_weather: {
    input: {
      location: string;
    };
    output: WeatherCardData;
  };
  display_stock_price: {
    input: {
      ticker: string;
    };
    output: {
      ticker: string;
      tradingViewSymbol?: string;
    };
  };
  display_financials: {
    input: {
      symbol?: string;
      ticker?: string;
      name?: string;
    };
    output: {
      symbol: string;
      name: string;
    };
  };
  show_map_carousel: {
    input: {
      location: string;
    };
    output: MapCardData;
  };
  display_stock_news: {
    input: {
      symbol: string;
    };
    output: {
      symbol: string;
    };
  };
  display_market_heatmap: {
    input: {
      type?: string;
    };
    output: {
      type: string;
    };
  };
  display_stock_screener: {
    input: {
      market?: string;
    };
    output: {
      market: string;
    };
  };
};

export type ChatUIMessage = UIMessage<never, AppDataParts, AppTools>;

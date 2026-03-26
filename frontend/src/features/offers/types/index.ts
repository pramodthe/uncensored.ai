export interface ProductCard {
  title: string;
  price: string;
  rating: number;
  image_url: string;
  merchant: string;
  source_id?: string;
}

export interface SponsoredOffer {
  id: string;
  title: string;
  content: string;
  cta: string;
  clickUrl: string;
  imageUrl: string;
  brand: string;
  price?: string;
}

export interface SponsoredOffersMeta {
  resolvedQuery: string;
  subject: string;
  confidence: number;
  suppressed: boolean;
  suppressionReason?: string | null;
  returnedCount: number;
}

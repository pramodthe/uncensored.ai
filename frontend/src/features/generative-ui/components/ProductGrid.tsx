import { ExternalLink, Star } from 'lucide-react';

import { GenerativeSection } from '@/features/generative-ui/components/GenerativeSection';
import type { ProductCard } from '@/features/offers/types';

interface ProductGridProps {
  products: ProductCard[];
}

export function ProductGrid({ products }: ProductGridProps) {
  if (products.length === 0) {
    return null;
  }

  return (
    <GenerativeSection
      eyebrow={<span>Products</span>}
      title="Related products"
      description="Structured product results returned alongside the answer."
    >
      <div className="grid gap-3 md:grid-cols-3">
        {products.map((product) => (
          <article key={`${product.title}-${product.merchant}`} className="overflow-hidden rounded-2xl border border-border bg-background">
            <div className="aspect-[4/3] bg-muted">
              {product.image_url ? (
                <img
                  src={product.image_url}
                  alt={product.title}
                  loading="lazy"
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="flex h-full items-center justify-center px-6 text-center text-sm text-muted-foreground">
                  Product image unavailable
                </div>
              )}
            </div>
            <div className="space-y-3 p-4">
              <div className="space-y-1">
                <p className="line-clamp-2 text-sm font-semibold text-foreground">{product.title}</p>
                <p className="text-xs uppercase tracking-wide text-muted-foreground">{product.merchant}</p>
              </div>
              <div className="flex items-center justify-between gap-3">
                <p className="text-base font-semibold text-foreground">{product.price}</p>
                <div className="inline-flex items-center gap-1 rounded-full border border-border px-2.5 py-1 text-xs text-muted-foreground">
                  <Star className="h-3.5 w-3.5 fill-current text-amber-500" />
                  <span>{product.rating.toFixed(1)}</span>
                </div>
              </div>
              {product.source_id ? (
                <p className="inline-flex items-center gap-1 text-xs text-muted-foreground">
                  <ExternalLink className="h-3.5 w-3.5" />
                  <span>Linked to source {product.source_id}</span>
                </p>
              ) : null}
            </div>
          </article>
        ))}
      </div>
    </GenerativeSection>
  );
}

import { Copy, Share2, ThumbsUp, ThumbsDown } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useState } from 'react';

interface ActionBarProps {
  messageId: string;
  onCopy: () => void;
  onShare?: () => void;
  onLike?: () => void;
  onDislike?: () => void;
}

export function ActionBar({
  onCopy,
  onShare,
  onLike,
  onDislike
}: ActionBarProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    onCopy();
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex items-center gap-2">
      <button
        onClick={handleCopy}
        className={cn(
          "rounded-2xl border px-3 py-2 text-[0.92rem] transition-all duration-300",
          copied
            ? "border-border bg-accent/60 text-foreground"
            : "border-border/60 bg-paper-elevated text-muted-foreground hover:text-foreground hover:bg-card"
        )}
        title="Copy response"
      >
        <Copy className="h-4 w-4" strokeWidth={1.55} />
      </button>

      {onShare && (
        <button
          onClick={onShare}
          className="rounded-2xl border border-border/60 bg-paper-elevated px-3 py-2 text-muted-foreground transition-all duration-300 hover:bg-card hover:text-foreground"
          title="Share response"
        >
          <Share2 className="h-4 w-4" strokeWidth={1.55} />
        </button>
      )}

      {onLike && (
        <button
          onClick={onLike}
          className="rounded-2xl border border-border/60 bg-paper-elevated px-3 py-2 text-muted-foreground transition-all duration-300 hover:bg-card hover:text-foreground"
          title="Like response"
        >
          <ThumbsUp className="h-4 w-4" strokeWidth={1.55} />
        </button>
      )}

      {onDislike && (
        <button
          onClick={onDislike}
          className="rounded-2xl border border-border/60 bg-paper-elevated px-3 py-2 text-muted-foreground transition-all duration-300 hover:bg-card hover:text-foreground"
          title="Dislike response"
        >
          <ThumbsDown className="h-4 w-4" strokeWidth={1.55} />
        </button>
      )}
    </div>
  );
}

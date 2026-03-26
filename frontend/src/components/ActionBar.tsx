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
          "p-2 rounded-lg transition-all duration-200 border",
          copied
            ? "bg-emerald-50 text-emerald-700 border-emerald-200"
            : "bg-background text-muted-foreground border-border hover:text-foreground hover:border-muted-foreground/40"
        )}
        title="Copy response"
      >
        <Copy className="w-4 h-4" />
      </button>

      {onShare && (
        <button
          onClick={onShare}
          className="p-2 rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground hover:border-muted-foreground/40 transition-all duration-200"
          title="Share response"
        >
          <Share2 className="w-4 h-4" />
        </button>
      )}

      {onLike && (
        <button
          onClick={onLike}
          className="p-2 rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground hover:border-muted-foreground/40 transition-all duration-200"
          title="Like response"
        >
          <ThumbsUp className="w-4 h-4" />
        </button>
      )}

      {onDislike && (
        <button
          onClick={onDislike}
          className="p-2 rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground hover:border-muted-foreground/40 transition-all duration-200"
          title="Dislike response"
        >
          <ThumbsDown className="w-4 h-4" />
        </button>
      )}
    </div>
  );
}

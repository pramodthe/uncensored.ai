import { memo } from 'react';
import { Streamdown } from 'streamdown';

interface MemoizedMarkdownRendererProps {
  content: string;
  isStreaming?: boolean;
}

function MarkdownRenderer({ content, isStreaming = false }: MemoizedMarkdownRendererProps) {
  return (
    <div className="max-w-none text-[15px] leading-7 text-foreground">
      <Streamdown
        animated={{ animation: 'fadeIn', duration: 120, easing: 'ease-out', sep: 'word' }}
        className="streamdown-content space-y-4 whitespace-normal [&>*:first-child]:mt-0 [&>*:last-child]:mb-0"
        controls={{
          code: { copy: true, download: true },
          table: { copy: true, download: true, fullscreen: false },
          mermaid: false,
        }}
        isAnimating={isStreaming}
        mode="streaming"
        parseIncompleteMarkdown
        components={{
          h1: ({ ...props }) => <h1 className="mt-6 text-2xl font-semibold tracking-tight" {...props} />,
          h2: ({ ...props }) => <h2 className="mt-5 text-xl font-semibold tracking-tight" {...props} />,
          h3: ({ ...props }) => <h3 className="mt-4 text-lg font-semibold tracking-tight" {...props} />,
          p: ({ ...props }) => <p className="my-2 text-[15px] leading-7 text-foreground" {...props} />,
          ul: ({ ...props }) => <ul className="my-3 list-disc pl-5 marker:text-muted-foreground" {...props} />,
          ol: ({ ...props }) => <ol className="my-3 list-decimal pl-5 marker:text-muted-foreground" {...props} />,
          li: ({ ...props }) => <li className="pl-1 [&>p]:my-0" {...props} />,
          blockquote: ({ ...props }) => (
            <blockquote className="rounded-r-lg bg-muted/30 py-1 text-sm italic" {...props} />
          ),
          a: ({ ...props }) => (
            <a
              className="break-words text-primary underline-offset-4 hover:underline"
              target="_blank"
              rel="noopener noreferrer"
              {...props}
            />
          ),
          img: ({ alt, ...props }) => (
            <img
              alt={alt ?? ''}
              className="my-3 max-h-64 w-auto max-w-full rounded-xl border border-border bg-muted/20 object-contain"
              loading="lazy"
              {...props}
            />
          ),
          table: ({ ...props }) => (
            <table className="my-4 w-full border-collapse overflow-hidden rounded-xl border border-border text-sm" {...props} />
          ),
          thead: ({ ...props }) => <thead className="bg-muted/50" {...props} />,
          tbody: ({ ...props }) => <tbody className="divide-y divide-border" {...props} />,
          tr: ({ ...props }) => <tr className="border-b border-border last:border-0" {...props} />,
          th: ({ ...props }) => <th className="px-3 py-2 text-left font-medium text-foreground" {...props} />,
          td: ({ ...props }) => <td className="px-3 py-2 align-top text-foreground/90" {...props} />,
          inlineCode: ({ ...props }) => (
            <code className="rounded bg-muted px-1.5 py-0.5 text-[0.9em] text-foreground" {...props} />
          ),
        }}
      >
        {content}
      </Streamdown>
    </div>
  );
}

export const MemoizedMarkdownRenderer = memo(
  MarkdownRenderer,
  (prevProps, nextProps) =>
    prevProps.content === nextProps.content && prevProps.isStreaming === nextProps.isStreaming
);

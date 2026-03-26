import { ExternalLink, FileText, ImageIcon, Link2 } from 'lucide-react';

import { GenerativeSection } from '@/features/generative-ui/components/GenerativeSection';
import type { AttachmentItem } from '@/features/generative-ui/types';

interface AttachmentGalleryProps {
  attachments: AttachmentItem[];
}

function getAttachmentIcon(kind: AttachmentItem['kind']) {
  switch (kind) {
    case 'image':
      return <ImageIcon className="h-4 w-4" />;
    case 'file':
      return <FileText className="h-4 w-4" />;
    case 'link':
      return <Link2 className="h-4 w-4" />;
    default:
      return <ExternalLink className="h-4 w-4" />;
  }
}

export function AttachmentGallery({ attachments }: AttachmentGalleryProps) {
  if (attachments.length === 0) {
    return null;
  }

  return (
    <GenerativeSection
      eyebrow={<span>Attachments</span>}
      title="Related assets"
      description="Linked files, images, and supporting resources attached to this response."
    >
      <div className="grid gap-3 md:grid-cols-2">
        {attachments.map((attachment) => (
          <a
            key={attachment.id}
            href={attachment.url}
            target="_blank"
            rel="noopener noreferrer"
            className="group flex min-w-0 gap-3 rounded-2xl border border-border bg-background p-4 transition-colors hover:border-foreground/20 hover:bg-muted/30"
          >
            <div className="mt-0.5 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-border bg-card text-muted-foreground">
              {getAttachmentIcon(attachment.kind)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-foreground">{attachment.title}</p>
              {attachment.subtitle ? (
                <p className="mt-1 text-sm text-muted-foreground">{attachment.subtitle}</p>
              ) : null}
              <p className="mt-2 inline-flex items-center gap-1 text-xs text-muted-foreground">
                <span className="uppercase tracking-wide">{attachment.kind}</span>
                <ExternalLink className="h-3.5 w-3.5 opacity-0 transition-opacity group-hover:opacity-100" />
              </p>
            </div>
          </a>
        ))}
      </div>
    </GenerativeSection>
  );
}
